"""Stage 2 (post-processing on internal validation) and test evaluation, from cached raw detections.

Commands:
  jobs --phase val|test --out FILE   list raw-detection jobs for scripts.comparacao_justa.deteccao
  select                             choose temporal k x geometry alpha x threshold per system/fold
  test                               evaluate both tracks on the fold test participants (once)
Environment-agnostic (no detector code): run with `.venv`.
"""
import argparse
import gzip
import json
import os
import statistics
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import joblib
import numpy as np

from algoritmos.geometria.calibracao import calibrate
from algoritmos.hibridos.individuos_temporal import predict_record
from scripts.analise.sensibilidade_individuos import evaluate_sensitivity
from scripts.comparacao_justa import avaliacao, dados, deteccao, plano

OUTPUT = plano.OUTPUT
SELECTION_DIR = OUTPUT / 'posprocessamento'
TEST_DIR = OUTPUT / 'teste'
IMAGE_SIZE = [640, 480]


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temporary.replace(path)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def reference_size(fold: dict) -> list:
    """Median over training participants of each participant's median 0/2 box size (sampled frames)."""
    widths, heights = [], []
    for participant in fold['train']:
        rows = [a for f in dados.sampled_frames(participant) for a in dados.annotations(participant, f) if a[0] in (0, 2)]
        widths.append(statistics.median(r[3] for r in rows))
        heights.append(statistics.median(r[4] for r in rows))
    return [float(statistics.median(widths)), float(statistics.median(heights))]


def finalize(kind: str, item: dict, threshold, nms: float, alpha: float, reference: list):
    boxes, labels, scores = item['boxes'].astype(float), item['labels'].astype(int), item['scores']
    if kind == 'network':
        keep = scores >= threshold
        boxes, labels, scores = boxes[keep], labels[keep], scores[keep]
    elif kind == 'hybrid':
        lite = dict(dimensions=0, nms=nms, classification=None, threshold=threshold)
        record = dict(boxes=boxes, features=np.zeros((len(boxes), 0)))
        if len(boxes):
            boxes, labels, scores = predict_record(record, lite, threshold=threshold, scores=scores.astype(float))
            boxes, labels, scores = np.asarray(boxes, float).reshape(-1, 4), np.asarray(labels, int), np.asarray(scores)
        else:
            boxes, labels, scores = np.empty((0, 4)), np.empty(0, int), np.empty(0)
    boxes = [list(map(float, b)) for b in boxes]
    if alpha != 1.0:
        chosen = [i for i, label in enumerate(labels) if int(label) in (0, 2)]
        resized = calibrate([boxes[i] for i in chosen], dict(alpha=alpha, reference_size=reference, image_size=IMAGE_SIZE))
        for i, box in zip(chosen, resized):
            boxes[i] = list(map(float, box))
    return boxes, [int(v) for v in labels], None if scores is None else [float(v) for v in scores]


def system_context(system: str, fold_number: int) -> dict:
    plan = plano.load()
    spec = plan['systems'][system]
    chosen = deteccao.selection(system, fold_number)['chosen']
    stage1 = chosen.get('confidence', chosen.get('threshold'))
    nms = spec['candidates'][0]['svm']['nms'] if spec['kind'] == 'hybrid' else None
    grid = spec.get('threshold_grid') or [None]
    return dict(plan=plan, spec=spec, kind=spec['kind'], fold=plan['folds'][fold_number], stage1=stage1, nms=nms, grid=grid,
                semantics='native_classes' if spec['kind'] == 'classic' else 'individual_only')


def load_raw(system, fold, k, participants, frame_set):
    return [(p, item) for p in participants
            for item in joblib.load(deteccao.raw_path(system, fold, k, p, frame_set))['frames']]


def rows_for(context, raw, threshold, alpha, reference):
    rows = []
    for participant, item in raw:
        boxes, labels, scores = finalize(context['kind'], item, threshold, context['nms'], alpha, reference)
        rows.append(avaliacao.row(participant, item['frame'], boxes, labels, scores, context['semantics']))
    return rows


def select_one(arguments) -> str:
    system, fold_number = arguments
    target = SELECTION_DIR / system / f'fold{fold_number}.json'
    if target.is_file():
        return 'cached'
    context = system_context(system, fold_number)
    fold = context['fold']
    reference = reference_size(fold)
    trials = []
    ks, alphas = context['plan']['protocol']['postprocessing']['temporal_k'], context['plan']['protocol']['postprocessing']['geometry_alpha']
    for k_index, k in enumerate(ks):
        raw = load_raw(system, fold_number, k, fold['validation'], 'sampled')
        for a_index, alpha in enumerate(alphas):
            for threshold in context['grid']:
                summary = avaliacao.summarize(rows_for(context, raw, threshold, alpha, reference))
                trials.append(dict(k=k, alpha=alpha, threshold=threshold, k_index=k_index, a_index=a_index,
                                   **{n: summary[n] for n in ('f1', 'tp', 'fp', 'fn', 'precision', 'recall')}))
    best = max(trials, key=lambda t: (t['f1'], -t['k_index'], -t['a_index'], t['threshold'] if t['threshold'] is not None else 0))
    bruta = dict(k=1, alpha=1.0, threshold=context['stage1'])
    write_json(target, dict(system=system, fold=fold_number, plan_sha256=context['plan']['sha256'], reference_size=reference,
                            tracks=dict(bruta=bruta, pipeline={n: best[n] for n in ('k', 'alpha', 'threshold')}),
                            pipeline_val=best, trials=trials, created_at=datetime.now(timezone.utc).isoformat()))
    return f"k{best['k']} a{best['alpha']} t{best['threshold']} f1={best['f1']:.4f}"


def jobs(phase: str, systems: list) -> list:
    plan = plano.load()
    result = []
    for system in systems:
        for fold in plan['folds']:
            if phase == 'val':
                result += [(system, fold['fold'], k, p, 'sampled') for k in plan['protocol']['postprocessing']['temporal_k']
                           for p in fold['validation']]
            else:
                tracks = read_json(SELECTION_DIR / system / f"fold{fold['fold']}.json")['tracks']
                ks = sorted({tracks['bruta']['k'], tracks['pipeline']['k']})
                result += [(system, fold['fold'], k, p, 'all') for k in ks for p in fold['test']]
                result += [(system, fold['fold'], tracks['pipeline']['k'], p, 'all') for p in fold['validation']]
    return result


def class_coverage(result: dict) -> dict:
    """Located small (class 2) and normal (class 0) annotations among individual matches."""
    aggregate = result['aggregate']
    return {key: aggregate.get(key) for key in ('recall_por_classe', 'matriz_0_2', 'classificacao_individuos') if key in aggregate}


def test_one(arguments) -> str:
    system, fold_number = arguments
    target = TEST_DIR / system / f'fold{fold_number}' / 'resumo.json'
    if target.is_file():
        return 'cached'
    context = system_context(system, fold_number)
    chosen = read_json(SELECTION_DIR / system / f'fold{fold_number}.json')
    summaries = {}
    for track, setting in chosen['tracks'].items():
        raw = load_raw(system, fold_number, setting['k'], context['fold']['test'], 'all')
        rows = rows_for(context, raw, setting['threshold'], setting['alpha'], chosen['reference_size'])
        for row in rows:
            row['annotations'] = avaliacao.annotations_for([row['id']])[row['id']]
        full = avaliacao.evaluate_predictions(rows, {r['id']: r['annotations'] for r in rows})
        group = full['aggregate']['por_grupo']['individuos']
        sensitivity = evaluate_sensitivity(rows)
        path = TEST_DIR / system / f'fold{fold_number}' / f'predicoes_{track}.json.gz'
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, 'wt', encoding='utf-8') as stream:
            json.dump(rows, stream)
        summaries[track] = dict(setting=setting, f1=group['f1'], tp=group['tp'], fp=group['fp'], fn=group['fn'],
                                precision=group.get('precisao'), recall=group.get('recall'),
                                by_participant={p: {n: v['por_grupo']['individuos'][n] for n in ('tp', 'fp', 'fn', 'f1')}
                                                for p, v in full['by_participant'].items()},
                                aggregate=full['aggregate'], sensitivity=sensitivity, frames=len(rows),
                                predictions=str(path.relative_to(dados.ROOT)))
    write_json(target, dict(system=system, fold=fold_number, test=context['fold']['test'], plan_sha256=context['plan']['sha256'],
                            tracks=summaries, created_at=datetime.now(timezone.utc).isoformat()))
    return ' '.join(f"{t}={s['f1']:.4f}" for t, s in summaries.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['jobs', 'select', 'test'])
    parser.add_argument('--phase', choices=['val', 'test'])
    parser.add_argument('--out')
    parser.add_argument('--systems', default=','.join(plano.load()['systems']))
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    args = parser.parse_args()
    systems = args.systems.split(',')
    if args.command == 'jobs':
        items = jobs(args.phase, systems)
        with open(args.out, 'w', encoding='utf-8') as stream:
            json.dump(items, stream)
        print(len(items), 'jobs')
        return
    plan = plano.load()
    tasks = [(s, f['fold']) for s in systems for f in plan['folds']]
    function = select_one if args.command == 'select' else test_one
    with ProcessPoolExecutor(args.workers) as pool:
        for task, status in zip(tasks, pool.map(function, tasks)):
            print(args.command, task, status, flush=True)


if __name__ == '__main__':
    main()
