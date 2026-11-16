"""Tracking cycle over saved detections: no inference, no training.

Phases: prepare -> selection -> final. Selection freezes one tracker condition
per detector before the final panel is read.
"""
import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from algoritmos.rastreamento.rastreador import Tracker, validate_config
from scripts.analise.avaliacao_rastreamento import clear_and_identity, combine_clear, combine_hota, hota
from scripts.temporais.inventario import read_annotations
from scripts.temporais.planos import read, save

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / 'scripts/rastreamento/plano.json'
INDEX = ROOT / 'resultados/rastreamento_20261116.json'
OUTPUT = ROOT / 'resultados/rastreamento'
INVENTORY = ROOT / 'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json'
GEOMETRY = ROOT / 'resultados/geometria_20261116.json'
PHASES = ('selection', 'final')
INDIVIDUALS = (0, 2)
BASE = dict(association='iou', threshold=0.3, motion='none', max_age=1, min_hits=1, high_score=None,
            process_noise=1.0, measurement_noise=1.0)
CONDITIONS = {
    't01': dict(BASE),
    't02': dict(BASE, motion='kalman'),
    't03': dict(BASE, motion='kalman', max_age=30),
    't04': dict(BASE, motion='kalman', max_age=30, min_hits=3),
    't05': dict(BASE, motion='kalman', max_age=30, association='centre', threshold=10.0),
    't06': dict(BASE, motion='kalman', max_age=30, high_score=0.5),
}
DETECTORS = {'yolo': list(CONDITIONS), 'blobs_hibrido': [c for c in CONDITIONS if c != 't06'],
             'oraculo': [c for c in CONDITIONS if c != 't06']}
CRITERIA = {'iou': dict(kind='iou'), 'centro_10px': dict(kind='centre', limit=10.0)}
CODE = ('algoritmos/rastreamento/rastreador.py', 'scripts/rastreamento/executar.py',
        'scripts/analise/avaliacao_rastreamento.py')
DECISION = ('Per detector, on selection videos: the condition with the highest combined HOTA (IoU similarity); '
            'ties keep the lowest condition ID. Frozen before the final panel is read.')


def digest(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def detector_sources() -> dict:
    geometry = read(GEOMETRY)
    result = {}
    for detector in ('yolo', 'blobs_hibrido'):
        winner = geometry['freezes']['systems'][detector]['winner']
        result[detector] = {phase: str(Path(geometry['panels'][phase]) / detector / f'predicoes_{winner}.json')
                            for phase in PHASES}
    return result


def build_plan() -> dict:
    sources = {d: {phase: dict(path=path, sha256=digest(path)) for phase, path in phases.items()}
               for d, phases in detector_sources().items()}
    return dict(cycle='rastreamento_20261116', authorization='Researcher set detection + tracking scope on 2026-11-16',
                conditions={name: validate_config(c) for name, c in CONDITIONS.items()}, detectors=DETECTORS,
                sources=sources, oracle='annotated boxes used as detections; upper bound, not a candidate',
                geometry_index_sha256=digest(GEOMETRY), inventory_sha256=digest(INVENTORY), criteria=CRITERIA,
                primary='HOTA with IoU similarity, combined over videos', matching_threshold=0.5,
                decision=DECISION, phases=list(PHASES), code={name: digest(ROOT / name) for name in CODE},
                reference='labels_ftid, classes 0 and 2; clusters excluded without ignore region',
                historical_exposure='Videos were used by the detection cycles; tracking had not used them before.',
                budget='16 detector-condition pairs x 11760 frames; no inference, no fitting; one attempt')


def ground_truth(video: dict) -> list:
    """Per frame: list of (identity, box) for individuals, checked against labels/."""
    frames = []
    for annotation in video['annotations']:
        path = Path(annotation['path'])
        if digest(path) != annotation['sha256']:
            raise ValueError('annotation changed: ' + str(path))
        identities = path.parent.parent / 'labels_ftid' / (path.stem + '_with_ftid.txt')
        rows = [line.split() for line in identities.read_text(encoding='utf-8').splitlines() if line.strip()]
        plain = read_annotations(path)
        if len(rows) != len(plain):
            raise ValueError('identity file differs from labels: ' + str(identities))
        frame = []
        for row, (label, x, y, w, h) in zip(rows, plain):
            if int(row[1]) != label or any(abs(float(a) - b) > 1e-9 for a, b in zip(row[2:], (x, y, w, h))):
                raise ValueError('identity file differs from labels: ' + str(identities))
            if label in INDIVIDUALS:
                frame.append((row[0], [(x - w / 2) * video['width'], (y - h / 2) * video['height'],
                                       w * video['width'], h * video['height']]))
        frames.append(frame)
    return frames


def run_video(args: tuple) -> dict:
    detector, participant, phase, batch, plan = args
    video = next(v for v in read(INVENTORY)['videos'] if v['participant'] == participant)
    truth = ground_truth(video)
    if detector == 'oraculo':
        detections = [([box for _, box in frame], [1.0] * len(frame)) for frame in truth]
    else:
        source = plan['sources'][detector][phase]
        if digest(source['path']) != source['sha256']:
            raise ValueError('detector predictions changed: ' + detector)
        rows = sorted((r for r in read(source['path']) if str(r['participant']) == participant),
                      key=lambda r: int(r['frame_index']))
        if [int(r['frame_index']) for r in rows] != list(range(len(truth))):
            raise ValueError('detections do not cover every frame: ' + participant)
        detections = []
        for row in rows:
            keep = [i for i, label in enumerate(row['labels']) if int(label) in INDIVIDUALS]
            detections.append(([row['boxes'][i] for i in keep], [row['scores'][i] for i in keep]))
    folder = Path(batch) / detector
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for name in plan['detectors'][detector]:
        tracker = Tracker(plan['conditions'][name])
        tracks = [tracker.update(boxes, scores) for boxes, scores in detections]
        with open(folder / f'trajetorias_{name}__video_{participant}.csv', 'w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream, delimiter=';')
            writer.writerow(['quadro', 'identidade', 'x', 'y', 'largura', 'altura'])
            for frame, items in enumerate(tracks):
                writer.writerows([frame, identity, *box] for identity, box in items)
        sequence = list(zip(truth, tracks))
        metrics = {}
        for criterion, spec in plan['criteria'].items():
            h = hota(sequence, spec)
            parts = {k: v.tolist() for k, v in h.pop('parts').items()}
            metrics[criterion] = dict(hota=h, hota_parts=parts,
                                      clear=clear_and_identity(sequence, spec, plan['matching_threshold']))
        result[name] = dict(metrics=metrics, tracks_sha256=digest(folder / f'trajetorias_{name}__video_{participant}.csv'))
    return dict(detector=detector, participant=participant, frames=len(truth), conditions=result)


def combine(videos: list, name: str, criterion: str) -> dict:
    import numpy as np
    parts = [{k: np.asarray(v) for k, v in video['conditions'][name]['metrics'][criterion]['hota_parts'].items()} for video in videos]
    combined = combine_hota(parts)
    combined.pop('parts')
    return dict(hota=combined, clear=combine_clear([v['conditions'][name]['metrics'][criterion]['clear'] for v in videos]))


def decide(combined: dict) -> dict:
    """combined maps condition -> metrics by criterion, for one detector."""
    scores = {name: metrics['iou']['hota']['hota'] for name, metrics in combined.items()}
    winner = min(scores, key=lambda name: (-scores[name], name))
    return dict(winner=winner, hota=scores, rule=DECISION, no_further_tuning=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('prepare',) + PHASES, required=True)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    if args.phase == 'prepare':
        if PLAN.exists():
            raise FileExistsError('plan already frozen; refusing to overwrite: ' + str(PLAN))
        save(PLAN, build_plan())
        print(PLAN, flush=True)
        return
    plan = read(PLAN)
    if plan['code'] != {name: digest(ROOT / name) for name in CODE} or plan['inventory_sha256'] != digest(INVENTORY):
        raise ValueError('code or inventory changed after the plan was frozen')
    index = read(INDEX) if INDEX.exists() else dict(cycle=plan['cycle'], plan_sha256=digest(PLAN), panels={}, freezes=None)
    if index['plan_sha256'] != digest(PLAN) or args.phase in index['panels']:
        raise ValueError('index belongs to another plan or phase already executed')
    if args.phase == 'final' and not index['freezes']:
        raise ValueError('selection freeze is mandatory before the final panel')
    batch = OUTPUT / args.phase / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    batch.mkdir(parents=True)
    save(batch / 'plano.json', plan)
    try:
        participants = [v['participant'] for v in read(INVENTORY)['videos'] if v['split'] == args.phase]
        jobs = [(d, p, args.phase, str(batch), plan) for d in plan['detectors'] for p in participants]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            results = list(pool.map(run_video, jobs))
        detectors = {}
        for detector, names in plan['detectors'].items():
            videos = [r for r in results if r['detector'] == detector]
            detectors[detector] = dict(
                videos={v['participant']: v for v in videos},
                combined={name: {c: combine(videos, name, c) for c in plan['criteria']} for name in names})
        summary = dict(phase=args.phase, plan_sha256=digest(PLAN), participants=participants, detectors=detectors)
        if args.phase == 'selection':
            summary['freezes'] = {d: decide(v['combined']) for d, v in detectors.items()}
        else:
            summary['freezes'] = index['freezes']['detectors']
        save(batch / 'resumo.json', summary)
        if args.phase == 'selection':
            save(batch / 'congelamento.json', dict(detectors=summary['freezes'], plan_sha256=digest(PLAN),
                                                   summary_sha256=digest(batch / 'resumo.json')))
            index['freezes'] = dict(detectors=summary['freezes'], path=str(batch / 'congelamento.json'),
                                    sha256=digest(batch / 'congelamento.json'))
        from scripts.analise.relatorio_rastreamento import report
        report(batch)
        save(batch / 'execucao.json', dict(status='computed_pending_visual_audit', frames={p: detectors['oraculo']['videos'][p]['frames'] for p in participants}))
        index['panels'][args.phase] = str(batch)
        save(INDEX, index)
        print(batch, flush=True)
    except Exception as error:
        save(batch / 'execucao.json', dict(status='failed', error=repr(error)))
        raise


if __name__ == '__main__':
    main()
