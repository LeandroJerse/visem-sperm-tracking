"""Participant-grouped 5-fold cross-validation of the YOLO configuration chosen in round1.

Complementary analysis: nothing is tuned on the folds. Configuration,
confidence and box calibration come frozen from the main protocol.
Subcommands: prepare, train --fold N, evaluate --fold N, summarize.
"""
import argparse
import importlib.metadata
import random
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2

from scripts.modernos.yolo.dataset import INVENTORY, ROOT, annotated_indices, convert_labels, digest, read, save, verify_artifacts
from scripts.modernos.yolo.round1 import CONDITIONS, ROUND0, base_config, convert_two_classes
from scripts.temporais.inventario import read_annotations

POOL = ROOT / 'resultados/datasets/yolo_individuos/cycle_cv_20261116'
MODELS = ROOT / 'algoritmos/modernos/yolo/modelos/cv'
RESULTS = ROOT / 'resultados/modernos/yolo_cv'
PLAN = ROOT / 'scripts/modernos/yolo/plano_cv.json'
SELECTION, FINAL = ('13', '29', '52', '54'), ('14', '24', '38', '82')
SEED = 42
INDIVIDUALS = (0, 2)


def build_folds(participants: list) -> list:
    """Two folds reuse the existing selection and final sets; the other twelve are split by seed."""
    development = sorted(set(participants) - set(SELECTION) - set(FINAL), key=int)
    if len(set(participants)) != 20 or len(development) != 12:
        raise ValueError('expected twenty participants including the selection and final panels')
    random.Random(SEED).shuffle(development)
    tests = [list(SELECTION), list(FINAL)] + [sorted(development[i:i + 4], key=int) for i in range(0, 12, 4)]
    folds = []
    for number, test in enumerate(tests):
        others = sorted(set(participants) - set(test), key=int)
        random.Random(SEED + 1 + number).shuffle(others)
        folds.append(dict(fold=number, test=test, validation=sorted(others[:3], key=int), train=sorted(others[3:], key=int)))
    return folds


def prepare(condition: str, confidence: float, alpha: float):
    if PLAN.exists():
        raise FileExistsError('cross-validation plan already frozen: ' + str(PLAN))
    inventory = read(INVENTORY)
    two_classes = CONDITIONS[condition]['dataset'] == 'two_classes'
    artifacts, samples, exclusions = {}, [], []
    for video in inventory['videos']:
        participant, path = video['participant'], Path(video['video_path'])
        verify_artifacts({str(path): video['video_sha256']})
        selected, missing = annotated_indices(path.parent / 'labels', participant, video['frame_count'])
        exclusions += [dict(participant=participant, frame_index=i, reason='missing_annotation_not_background') for i in missing]
        selected = set(selected)
        for folder in ('images', 'labels'):
            (POOL / folder / participant).mkdir(parents=True, exist_ok=True)
        capture, count = cv2.VideoCapture(str(path)), 0
        try:
            while True:
                ok, image = capture.read()
                if not ok:
                    break
                frame, count = count, count + 1
                if frame not in selected:
                    continue
                annotation = path.parent / 'labels' / f'{participant}_frame_{frame}.txt'
                original = read_annotations(annotation)
                converted = convert_two_classes(original) if two_classes else convert_labels(original)
                stem = f'{participant}_frame_{frame}'
                image_path, label_path = POOL / 'images' / participant / (stem + '.png'), POOL / 'labels' / participant / (stem + '.txt')
                ok, encoded = cv2.imencode('.png', image)
                if not ok:
                    raise ValueError('image encoding failed')
                encoded.tofile(image_path)
                label_path.write_text('\n'.join(' '.join(map(str, row)) for row in converted), encoding='utf-8')
                artifacts[str(image_path)], artifacts[str(label_path)] = digest(image_path), digest(label_path)
                samples.append(dict(participant=participant, frame_index=frame, image_path=str(image_path),
                                    annotation_path=str(annotation), annotation_sha256=digest(annotation)))
            if count != video['frame_count']:
                raise ValueError('incomplete video decoding')
        finally:
            capture.release()
        print('POOL', participant, sum(s['participant'] == participant for s in samples), flush=True)
    participants = [v['participant'] for v in inventory['videos']]
    folds = build_folds(participants)
    names = 'names:\n  0: normal\n  1: pequeno\n' if two_classes else 'names:\n  0: individuo\n'
    for fold in folds:
        folder = POOL / f'fold{fold["fold"]}'
        folder.mkdir(exist_ok=True)
        for split in ('train', 'validation'):
            listing = folder / f'{split}.txt'
            listing.write_text('\n'.join(s['image_path'].replace('\\', '/') for s in samples if s['participant'] in fold[split]), encoding='utf-8')
            artifacts[str(listing)] = digest(listing)
        yaml_path = folder / 'data.yaml'
        yaml_path.write_text(f'path: "{POOL.as_posix()}"\ntrain: fold{fold["fold"]}/train.txt\nval: fold{fold["fold"]}/validation.txt\n' + names, encoding='utf-8')
        artifacts[str(yaml_path)] = digest(yaml_path)
        fold['images'] = {split: sum(s['participant'] in fold[split] for s in samples) for split in ('train', 'validation')}
    save(POOL / 'manifesto.json', dict(artifacts=artifacts, samples=samples, exclusions=exclusions,
                                       counts=dict(Counter(s['participant'] for s in samples)), two_classes=two_classes))
    save(PLAN, dict(cycle='yolo_cv_20261116', authorization='Researcher approved grouped cross-validation on 2026-11-16',
                    purpose='Complementary estimate over 20 participants; nothing is tuned on the folds',
                    condition=condition, changed_from_round0=CONDITIONS[condition]['change'], two_classes=two_classes,
                    training_config={**base_config(), **CONDITIONS[condition]['change']}, confidence=confidence,
                    calibration_alpha=alpha, calibration_rule='median of per-participant medians over the training list of each fold',
                    folds=folds, seed=SEED, pool_manifest_sha256=digest(POOL / 'manifesto.json'),
                    inventory_sha256=digest(INVENTORY), pretrained_sha256=read(ROUND0 / 'pretreino.json')['sha256'],
                    historical_exposure='All participants were used in earlier experiments; folds reduce, but do not remove, '
                                        'the effect of choosing the configuration on part of these data.'))
    print(PLAN, [f['images'] for f in folds], flush=True)


def train(number: int):
    plan = read(PLAN)
    fold = plan['folds'][number]
    verify_artifacts({k: v for k, v in read(POOL / 'manifesto.json')['artifacts'].items() if f'fold{number}' in k})
    import torch
    from ultralytics import YOLO, settings
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    pretrained = ROOT / 'algoritmos/modernos/yolo/pretreinados'
    settings.update({'weights_dir': str(pretrained)})
    if digest(pretrained / 'yolo11s.pt') != plan['pretrained_sha256']:
        raise ValueError('pretrained weights differ from round0')
    directory = MODELS / f'fold{number}' / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    directory.mkdir(parents=True)
    config = dict(plan['training_config'], data=str(POOL / f'fold{number}' / 'data.yaml'), project=str(directory),
                  name='treino', exist_ok=False)
    save(directory / 'plano.json', dict(fold=fold, config=config, plan_sha256=digest(PLAN),
                                        packages={n: importlib.metadata.version(n) for n in ('torch', 'torchvision', 'ultralytics')}))
    try:
        YOLO(pretrained / 'yolo11s.pt').train(**config)
        weights = directory / 'treino/weights/best.pt'
        save(directory / 'execucao.json', dict(status='trained', weights=str(weights), weights_sha256=digest(weights)))
    except Exception as error:
        save(directory / 'execucao.json', dict(status='failed', error=repr(error)))
        raise
    print('TRAINED', directory, flush=True)


def reference_size(participants: list, inventory: dict) -> list:
    sizes = {v['participant']: (v['width'], v['height'], Path(v['video_path']).parent / 'labels') for v in inventory['videos']}
    widths, heights = [], []
    for participant in participants:
        width, height, folder = sizes[participant]
        w, h = [], []
        for path in folder.glob('*.txt'):
            for label, _, _, bw, bh in read_annotations(path):
                if label in INDIVIDUALS:
                    w.append(bw * width)
                    h.append(bh * height)
        widths.append(statistics.median(w))
        heights.append(statistics.median(h))
    return [statistics.median(widths), statistics.median(heights)]


def evaluate(number: int):
    from algoritmos.geometria.calibracao import calibrate
    from algoritmos.modernos.yolo.detector import Detector
    from algoritmos.modernos.yolo.detector_classes import ClassDetector
    from algoritmos.rastreamento.rastreador import Tracker
    from scripts.analise.avaliacao_rastreamento import clear_and_identity, hota
    from scripts.analise.avaliacao_temporal import evaluate_predictions
    from scripts.analise.sensibilidade_individuos import evaluate_sensitivity
    from scripts.rastreamento.executar import CONDITIONS as TRACKERS, CRITERIA
    plan, inventory = read(PLAN), read(INVENTORY)
    fold = plan['folds'][number]
    attempts = sorted((MODELS / f'fold{number}').glob('batch__*'))
    execution = read(attempts[-1] / 'execucao.json')
    if execution['status'] != 'trained' or digest(execution['weights']) != execution['weights_sha256']:
        raise ValueError('fold not trained or weights changed')
    model = (ClassDetector if plan['two_classes'] else Detector)(execution['weights'])
    reference = reference_size(fold['train'], inventory)
    batch = RESULTS / f'fold{number}' / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    batch.mkdir(parents=True)
    rows, tracking, excluded = [], {}, []
    for participant in fold['test']:
        video = next(v for v in inventory['videos'] if v['participant'] == participant)
        labels = Path(video['video_path']).parent
        capture, truth_frames, tracked = cv2.VideoCapture(video['video_path']), [], []
        tracker = Tracker(TRACKERS['t06'])
        try:
            for frame in range(video['frame_count']):
                ok, image = capture.read()
                if not ok:
                    raise ValueError('truncated video')
                annotation = labels / 'labels' / f'{participant}_frame_{frame}.txt'
                if not annotation.is_file():
                    excluded.append(dict(participant=participant, frame_index=frame, reason='missing_annotation_not_background'))
                    continue
                truth = [[c, (x - w / 2) * video['width'], (y - h / 2) * video['height'], w * video['width'], h * video['height']]
                         for c, x, y, w, h in read_annotations(annotation)]
                prediction = model.predict(image, plan['confidence'])
                rows.append(dict(id=f'{participant}:{frame}', participant=participant, frame_index=frame, annotations=truth, **prediction))
                identities = [line.split()[0] for line in (labels / 'labels_ftid' / f'{participant}_frame_{frame}_with_ftid.txt')
                              .read_text(encoding='utf-8').splitlines() if line.strip()]
                if len(identities) != len(truth):
                    raise ValueError('identity file differs from labels')
                truth_frames.append([(i, t[1:]) for i, t in zip(identities, truth) if int(t[0]) in INDIVIDUALS])
                keep = [i for i, label in enumerate(prediction['labels']) if int(label) in INDIVIDUALS]
                boxes = calibrate([prediction['boxes'][i] for i in keep],
                                  dict(alpha=plan['calibration_alpha'], reference_size=reference, image_size=[video['width'], video['height']]))
                tracked.append(tracker.update(boxes, [prediction['scores'][i] for i in keep]))
        finally:
            capture.release()
        sequence = list(zip(truth_frames, tracked))
        tracking[participant] = {}
        for name, spec in CRITERIA.items():
            h = hota(sequence, spec)
            parts = {k: v.tolist() for k, v in h.pop('parts').items()}
            tracking[participant][name] = dict(hota=h, hota_parts=parts, clear=clear_and_identity(sequence, spec, 0.5))
        print('EVALUATED', participant, len(truth_frames), flush=True)
    conditions = {}
    for name, alpha in (('a100', 1.0), ('calibrado', plan['calibration_alpha'])):
        candidate = []
        for row in rows:
            video = next(v for v in inventory['videos'] if v['participant'] == row['participant'])
            keep = [i for i, label in enumerate(row['labels']) if int(label) in INDIVIDUALS]
            boxes = [list(map(float, b)) for b in row['boxes']]
            for i, box in zip(keep, calibrate([row['boxes'][i] for i in keep], dict(alpha=alpha, reference_size=reference,
                                                                                     image_size=[video['width'], video['height']]))):
                boxes[i] = box
            candidate.append(dict(row, boxes=boxes))
        conditions[name] = dict(alpha=alpha, summary=evaluate_predictions(candidate, {r['id']: r['annotations'] for r in candidate}),
                                sensitivity=evaluate_sensitivity(candidate))
    save(batch / 'predicoes_yolo.json', rows)
    save(batch / 'resumo.json', dict(fold=fold, plan_sha256=digest(PLAN), weights_sha256=execution['weights_sha256'],
                                     reference_size=reference, frames=len(rows), excluded=excluded,
                                     conditions=conditions, tracking=tracking))
    save(batch / 'execucao.json', dict(status='computed', frames=len(rows)))
    print(batch, flush=True)


def summarize():
    import numpy as np
    from scripts.analise.avaliacao_rastreamento import combine_clear, combine_hota
    plan = read(PLAN)
    participants, tracking, folds = {}, {}, {}
    for fold in plan['folds']:
        batches = sorted((RESULTS / f'fold{fold["fold"]}').glob('batch__*'))
        summary = read(batches[-1] / 'resumo.json')
        folds[str(fold['fold'])] = str(batches[-1])
        for name, condition in summary['conditions'].items():
            for participant, metrics in condition['summary']['by_participant'].items():
                entry = participants.setdefault(participant, dict(fold=fold['fold']))
                entry[name] = metrics['por_grupo']['individuos']
                entry[name + '_classe2'] = metrics['cobertura_por_classe']['2']
                entry[name + '_centro'] = condition['sensitivity']['centro_10px']['by_participant'][participant]
                entry[name + '_iou030'] = condition['sensitivity']['iou_030']['by_participant'][participant]
        tracking.update(summary['tracking'])
    if len(participants) != 20:
        raise ValueError('cross-validation incomplete')
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, 20, (2000, 20))
    order = sorted(participants, key=int)

    def pooled(key):
        counts = np.array([[participants[p][key][k] for k in ('tp', 'fp', 'fn')] for p in order], dtype=float)
        total = counts.sum(0)
        f1 = lambda c: 2 * c[..., 0] / np.maximum(2 * c[..., 0] + c[..., 1] + c[..., 2], 1)
        boot = f1(counts[draws].sum(1))
        return dict(tp=int(total[0]), fp=int(total[1]), fn=int(total[2]), f1=float(f1(total)),
                    macro_f1=float(np.mean([participants[p][key]['f1'] or 0.0 for p in order])),
                    interval_95=np.quantile(boot, [.025, .975]).tolist())

    detection = {key: pooled(key) for key in ('a100', 'calibrado', 'a100_centro', 'calibrado_centro', 'a100_iou030', 'calibrado_iou030')}
    combined = {}
    for criterion in ('iou', 'centro_10px'):
        h = combine_hota([{k: np.asarray(v) for k, v in tracking[p][criterion]['hota_parts'].items()} for p in order])
        h.pop('parts')
        combined[criterion] = dict(hota=h, clear=combine_clear([tracking[p][criterion]['clear'] for p in order]))
    save(RESULTS / 'indice.json', dict(plan_sha256=digest(PLAN), folds=folds, participants=participants, detection=detection,
                                       tracking=combined, tracking_by_participant={p: {c: dict(hota=tracking[p][c]['hota'], clear=tracking[p][c]['clear'])
                                                                                      for c in tracking[p]} for p in order},
                                       bootstrap='percentile, 2000 replicates over the 20 participants, seed 42; exploratory'))
    print(RESULTS / 'indice.json', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--condition', choices=list(CONDITIONS), required=True)
    p.add_argument('--confidence', type=float, required=True)
    p.add_argument('--alpha', type=float, required=True)
    for name in ('train', 'evaluate'):
        commands.add_parser(name).add_argument('--fold', type=int, choices=range(5), required=True)
    commands.add_parser('summarize')
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.condition, args.confidence, args.alpha)
    elif args.command == 'train':
        train(args.fold)
    elif args.command == 'evaluate':
        evaluate(args.fold)
    else:
        summarize()


if __name__ == '__main__':
    main()
