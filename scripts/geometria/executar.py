"""Geometry calibration cycle over saved boxes: no inference, no training.

Phases run in order: prepare -> selection_images -> selection -> final.
The selection phase freezes one alpha per system before the final panel is read.
"""
import argparse
import hashlib
import statistics
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from algoritmos.geometria.calibracao import calibrate, validate_config
from scripts.analise.avaliacao_temporal import evaluate_predictions, paired_bootstrap
from scripts.analise.sensibilidade_individuos import CRITERIA, evaluate_sensitivity
from scripts.temporais.inventario import PARTITIONS, read_annotations
from scripts.temporais.planos import read, save

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / 'scripts/geometria/plano.json'
INDEX = ROOT / 'resultados/geometria_20261116.json'
OUTPUT = ROOT / 'resultados/geometria'
INVENTORY = ROOT / 'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json'
PANELS = ROOT / 'resultados/paineis_pequenos_20261020.json'
YOLO_INDEX = ROOT / 'resultados/modernos/yolo/indice.json'
REGISTERED = ROOT / 'analise/sintese_global_20261028/evidencias.json'
LABELS = ROOT / 'bases_de_dados/visem_tracking/dataset/Train'
PHASES = ('selection_images', 'selection', 'final')
ALPHAS = {'a100': 1.0, 'a050': 0.5, 'a000': 0.0}
CONTROL = 'a100'
HYBRIDS = ('limiarizacao_hibrido', 'blobs_hibrido', 'watershed_hibrido')
SYSTEMS = ('yolo',) + HYBRIDS
REGISTERED_KEYS = {'yolo': 'YOLO', **{name: name for name in HYBRIDS}}
INDIVIDUALS = (0, 2)
CODE = ('algoritmos/geometria/calibracao.py', 'scripts/geometria/executar.py',
        'scripts/analise/sensibilidade_individuos.py', 'scripts/analise/avaliacao_temporal.py',
        'scripts/analise/avaliacao_individuos.py', 'scripts/analise/avaliacao_deteccao.py')
DECISION = ('Per system, on selection videos: among alpha < 1 with grouped 0/2 F1 strictly above '
            'the control and class-2 localized count not below the control, choose the highest F1; '
            'ties between candidates keep the larger alpha; otherwise keep the control. '
            'Frozen before the final panel is read; the researcher decides promotion.')


def digest(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def reference_size(inventory: dict) -> dict:
    """Median of per-participant medians of class 0/2 box sizes, training labels only."""
    sizes = {v['participant']: (v['width'], v['height']) for v in inventory['videos']}
    per_participant, manifest = {}, hashlib.sha256()
    for participant in sorted(PARTITIONS['train'], key=int):
        width, height = sizes[participant]
        widths, heights = [], []
        for path in sorted((LABELS / participant / 'labels').glob('*.txt')):
            manifest.update(f'{participant}/{path.name}:{digest(path)}\n'.encode())
            for label, _, _, w, h in read_annotations(path):
                if label in INDIVIDUALS:
                    widths.append(w * width)
                    heights.append(h * height)
        if not widths:
            raise ValueError(f'no individual annotations for participant {participant}')
        per_participant[participant] = dict(width=statistics.median(widths), height=statistics.median(heights),
                                            boxes=len(widths))
    reference = [statistics.median(v['width'] for v in per_participant.values()),
                 statistics.median(v['height'] for v in per_participant.values())]
    return dict(reference_size=reference, per_participant=per_participant,
                participants=sorted(per_participant, key=int), labels_manifest_sha256=manifest.hexdigest(),
                rule='median over training participants of per-participant medians; classes 0 and 2')


def source_paths() -> dict:
    panels, yolo = read(PANELS), read(YOLO_INDEX)
    result = {'yolo': {p['phase']: Path(p['batch']) / 'predicoes_yolo.json' for p in yolo['panels']}}
    for track in HYBRIDS:
        winner = panels['freezes'][track]['winner']
        result[track] = {phase: Path(panels['panels'][f'{track}/{phase}']) / f'predicoes_{winner}.json'
                         for phase in PHASES}
    return result


def build_plan() -> dict:
    inventory = read(INVENTORY)
    image_sizes = {(v['width'], v['height']) for v in inventory['videos']}
    if len(image_sizes) != 1:
        raise ValueError('calibration assumes a single image size')
    registered = {(r['key'], r['phase']): {k: r['metric'][k] for k in ('tp', 'fp', 'fn')}
                  for r in read(REGISTERED)['rows']}
    sources = {}
    for system, phases in source_paths().items():
        sources[system] = {phase: dict(path=str(path), sha256=digest(path),
                                       registered_control=registered[(REGISTERED_KEYS[system], phase)])
                           for phase, path in phases.items()}
    return dict(cycle='geometria_20261116', authorization='Researcher approved stage A on 2026-11-16',
                hypothesis='Annotated boxes follow a near-constant size centred on the head; detector sizes '
                           'diverge per participant. Shrinking sizes toward a training constant raises TP and lowers FP.',
                conditions=ALPHAS, control=CONTROL, image_size=list(image_sizes.pop()),
                reference=reference_size(inventory), scope='labels 0/2 only; class-1 detections unchanged',
                systems=list(SYSTEMS), phases=list(PHASES), sources=sources, decision=DECISION,
                primary_metric='grouped individuals 0/2 F1, exclusive matching, IoU >= 0.50',
                sensitivity=CRITERIA, inventory_sha256=digest(INVENTORY),
                code={name: digest(ROOT / name) for name in CODE},
                historical_exposure='Selection and final panels were read by the exploratory diagnosis of '
                                    '2026-11-16; final results are descriptive, not independent confirmation.',
                budget='3 conditions x 4 systems x 11820 frames re-evaluated; zero inference, zero fitting; one attempt')


def calibrated_rows(rows: list, alpha: float, plan: dict) -> list:
    config = validate_config(dict(alpha=alpha, reference_size=plan['reference']['reference_size'],
                                  image_size=plan['image_size']))
    result = []
    for row in rows:
        chosen = [i for i, label in enumerate(row['labels']) if int(label) in INDIVIDUALS]
        resized = calibrate([row['boxes'][i] for i in chosen], config)
        boxes = [list(map(float, box)) for box in row['boxes']]
        for i, box in zip(chosen, resized):
            boxes[i] = box
        result.append(dict(row, boxes=boxes))
    return result


def verify_annotations(rows: list, inventory: dict) -> int:
    """Saved annotations must equal the original label files of the inventory."""
    paths = {f"{v['participant']}:{a['frame_index']}": (a['path'], v['width'], v['height'])
             for v in inventory['videos'] for a in v.get('annotations', [])}
    paths.update({s['id']: (s['annotation_path'], s['width'], s['height']) for s in inventory['samples']})
    for row in rows:
        path, width, height = paths[row['id']]
        original = [[c, (x - w / 2) * width, (y - h / 2) * height, w * width, h * height]
                    for c, x, y, w, h in read_annotations(Path(path))]
        if len(original) != len(row['annotations']):
            raise ValueError(f"annotation count differs from original labels: {row['id']}")
        for a, b in zip(original, row['annotations']):
            if int(a[0]) != int(b[0]) or any(abs(u - v) > 1e-6 for u, v in zip(a[1:], b[1:])):
                raise ValueError(f"annotation differs from original labels: {row['id']}")
    return len(rows)


def run_system(args: tuple) -> dict:
    system, phase, batch, plan = args
    source = plan['sources'][system][phase]
    if digest(source['path']) != source['sha256']:
        raise ValueError(f'source predictions changed: {system}/{phase}')
    rows = read(source['path'])
    checked = verify_annotations(rows, read(INVENTORY))
    folder = Path(batch) / system
    folder.mkdir(parents=True)
    conditions = {}
    for name, alpha in plan['conditions'].items():
        candidate = calibrated_rows(rows, alpha, plan)
        summary = evaluate_predictions(candidate, {r['id']: r['annotations'] for r in candidate})
        save(folder / f'predicoes_{name}.json', candidate)
        conditions[name] = dict(alpha=alpha, summary=summary, sensitivity=evaluate_sensitivity(candidate),
                                predictions_sha256=digest(folder / f'predicoes_{name}.json'))
    control = conditions[plan['control']]['summary']['aggregate']['por_grupo']['individuos']
    reproduced = {k: control[k] for k in ('tp', 'fp', 'fn')}
    if reproduced != source['registered_control']:
        raise ValueError(f'control does not reproduce registered counts: {system}/{phase} {reproduced}')
    from scripts.analise.imagens_temporais import generate_gallery
    generate_gallery(folder)
    return dict(system=system, frames=len(rows), annotations_verified=checked, source=source,
                control_reproduced=True, conditions=conditions)


def individuals(condition: dict) -> dict:
    return condition['summary']['aggregate']['por_grupo']['individuos']


def small_located(condition: dict) -> int:
    return condition['summary']['aggregate']['cobertura_por_classe']['2']['localizadas']


def decide(conditions: dict, control: str = CONTROL) -> dict:
    """Apply the frozen decision rule to one system's selection-video results."""
    base_f1, base_small = individuals(conditions[control])['f1'] or 0.0, small_located(conditions[control])
    eligible = [(individuals(c)['f1'] or 0.0, c['alpha'], name) for name, c in conditions.items()
                if name != control and (individuals(c)['f1'] or 0.0) > base_f1 and small_located(c) >= base_small]
    winner = max(eligible)[2] if eligible else control
    return dict(winner=winner, promoted=winner != control, control=control, rule=DECISION,
                f1={name: individuals(c)['f1'] for name, c in conditions.items()},
                small_located={name: small_located(c) for name, c in conditions.items()})


def bootstrap(result: dict) -> dict:
    rows = [dict(config_id=name, participant=participant, **{k: metrics['por_grupo']['individuos'][k] for k in ('tp', 'fp', 'fn')})
            for name, condition in result['conditions'].items()
            for participant, metrics in condition['summary']['by_participant'].items()]
    return paired_bootstrap(rows, CONTROL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('prepare',) + PHASES, required=True)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if args.phase == 'prepare':
        if PLAN.exists():
            raise FileExistsError('plan already frozen; refusing to overwrite: ' + str(PLAN))
        save(PLAN, build_plan())
        print(PLAN, flush=True)
        return
    plan = read(PLAN)
    if plan['code'] != {name: digest(ROOT / name) for name in CODE}:
        raise ValueError('code changed after the plan was frozen')
    if plan['inventory_sha256'] != digest(INVENTORY):
        raise ValueError('inventory changed after the plan was frozen')
    index = read(INDEX) if INDEX.exists() else dict(cycle=plan['cycle'], plan_sha256=digest(PLAN), panels={}, freezes=None)
    if index['plan_sha256'] != digest(PLAN):
        raise ValueError('index belongs to a different plan')
    previous = PHASES[PHASES.index(args.phase) - 1] if args.phase != PHASES[0] else None
    if previous and previous not in index['panels']:
        raise ValueError(f'phase {previous} must be completed first')
    if args.phase in index['panels']:
        raise ValueError('phase already executed; a repetition needs an explicit new attempt')
    if args.phase == 'final' and not index['freezes']:
        raise ValueError('selection freeze is mandatory before the final panel')
    batch = OUTPUT / args.phase / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    batch.mkdir(parents=True)
    save(batch / 'plano.json', plan)
    try:
        jobs = [(system, args.phase, str(batch), plan) for system in plan['systems']]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            results = {r['system']: r for r in pool.map(run_system, jobs)}
        summary = dict(phase=args.phase, plan_sha256=digest(PLAN), systems=results)
        if args.phase == 'selection':
            freezes = {system: decide(result['conditions']) for system, result in results.items()}
            summary['freezes'] = freezes
        if args.phase == 'final':
            summary['freezes'] = index['freezes']['systems']
            summary['bootstrap'] = {system: bootstrap(result) for system, result in results.items()}
        save(batch / 'resumo.json', summary)
        if args.phase == 'selection':
            save(batch / 'congelamento.json', dict(systems=freezes, plan_sha256=digest(PLAN),
                                                   summary_sha256=digest(batch / 'resumo.json'), no_further_tuning=True))
            index['freezes'] = dict(systems=freezes, path=str(batch / 'congelamento.json'),
                                    sha256=digest(batch / 'congelamento.json'))
        from scripts.analise.relatorio_geometria import report
        report(batch)
        save(batch / 'execucao.json', dict(status='computed_pending_visual_audit', frames={s: r['frames'] for s, r in results.items()}))
        index['panels'][args.phase] = str(batch)
        save(INDEX, index)
        print(batch, flush=True)
    except Exception as error:
        save(batch / 'execucao.json', dict(status='failed', error=repr(error)))
        raise


if __name__ == '__main__':
    main()
