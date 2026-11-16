"""Round1 YOLO panels per condition, under the unchanged project matching protocol.

Mirrors scripts/modernos/yolo/avaliar.py (round0) with a condition-specific
output folder and detector. The final phase requires the round-level freeze.
"""
import argparse
import importlib.metadata
from datetime import datetime, timezone
from pathlib import Path

import cv2

from algoritmos.modernos.yolo.detector import INFERENCE, Detector
from algoritmos.modernos.yolo.detector_classes import ClassDetector
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.imagens_temporais import comparison, generate_gallery
from scripts.analise.sensibilidade_individuos import evaluate_sensitivity
from scripts.modernos.yolo.avaliar import THRESHOLDS, filtered
from scripts.modernos.yolo.dataset import INVENTORY, ROOT, digest, read, save, verify_artifacts
from scripts.modernos.yolo.round1 import CONDITIONS, CONTROL, RESULTS
from scripts.temporais.executar import annotations
from scripts.temporais.frames import clear_cache, read_window
from scripts.temporais.inventario import read_annotations
from scripts.temporais.videos import PlayableWriter, stream_windows

FREEZE = RESULTS / 'congelamento_round1.json'
PHASES = ('selection_images', 'selection', 'final')


def runtime_contract(condition: str) -> dict:
    files = ['algoritmos/modernos/yolo/detector.py', 'algoritmos/modernos/yolo/detector_classes.py',
             'scripts/modernos/yolo/avaliar_round1.py', 'scripts/modernos/yolo/avaliar.py',
             'scripts/analise/avaliacao_temporal.py', 'scripts/analise/avaliacao_individuos.py',
             'scripts/analise/avaliacao_deteccao.py', 'scripts/temporais/frames.py',
             'scripts/temporais/inventario.py', 'scripts/temporais/videos.py']
    versions = {}
    for name in ('torch', 'torchvision', 'ultralytics', 'numpy', 'scipy', 'opencv-python'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    two_classes = CONDITIONS[condition]['dataset'] == 'two_classes'
    return dict(inference=dict(INFERENCE, agnostic_nms=two_classes), matching_iou=.5,
                code={p: digest(ROOT / p) for p in files}, versions=versions)


def verify_freeze(freeze: dict, weights: Path, phase: str, condition: str):
    if freeze.get('runtime') != runtime_contract(condition):
        raise ValueError('inference/evaluation contract changed after selection')
    required = 'selection_images' if phase == 'selection' else 'selection'
    if freeze.get('phase') != required or freeze.get('condition') != condition:
        raise ValueError('freeze belongs to another phase or condition')
    if freeze.get('weights_sha256') != digest(weights) or freeze.get('inventory_sha256') != digest(INVENTORY):
        raise ValueError('weights or inventory changed after selection')
    if freeze.get('confidence') not in THRESHOLDS:
        raise ValueError('unplanned confidence')
    verify_artifacts(freeze['sources'])


def best_confidence(trials: list) -> dict:
    """Round0 rule: highest grouped F1, then closest to 0.25, then lower confidence."""
    return min(trials, key=lambda t: (-(t['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0),
                                      abs(t['confidence'] - .25), t['confidence']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--condition', choices=[c for c, v in CONDITIONS.items() if v['trained']], required=True)
    parser.add_argument('--weights', type=Path, required=True)
    parser.add_argument('--phase', choices=PHASES, required=True)
    parser.add_argument('--freeze', type=Path)
    args = parser.parse_args()
    weights = args.weights.resolve(strict=True)
    if args.phase != 'selection_images' and not args.freeze:
        parser.error('--freeze is mandatory after selection_images')
    if args.phase == 'final' and not FREEZE.exists():
        parser.error('round-level freeze is mandatory before any final inference')
    locked = read(args.freeze) if args.freeze else None
    if locked:
        verify_freeze(locked, weights, args.phase, args.condition)
    confidence = locked['confidence'] if locked else .01
    batch = RESULTS / args.condition / args.phase / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    batch.mkdir(parents=True)
    targets = batch / 'alvos'
    targets.mkdir()
    inventory = read(INVENTORY)
    sources = {str(INVENTORY): digest(INVENTORY), str(weights): digest(weights)}
    two_classes = CONDITIONS[args.condition]['dataset'] == 'two_classes'
    model = (ClassDetector if two_classes else Detector)(weights)
    rows, media = [], []
    save(batch / 'plano.json', dict(
        phase=args.phase, condition=args.condition, hypothesis=CONDITIONS[args.condition]['hypothesis'],
        weights=str(weights), weights_sha256=digest(weights), inventory_sha256=digest(INVENTORY),
        confidence=confidence, thresholds=THRESHOLDS, historical_exposure=True, model='YOLO11s',
        label_semantics='native_classes' if two_classes else 'individual_only',
        runtime=runtime_contract(args.condition), freeze_sha256=digest(args.freeze) if args.freeze else None,
        round_freeze_sha256=digest(FREEZE) if FREEZE.exists() else None))
    try:
        if args.phase == 'selection_images':
            for sample in inventory['samples']:
                if sample['split'] != 'selection':
                    continue
                verify_artifacts({sample['annotation_path']: sample['annotation_sha256']})
                sources[sample['annotation_path']] = sample['annotation_sha256']
                frames, local, _ = read_window(sample, 1)
                image = frames[local]
                image_path = targets / (sample['id'].replace(':', '_') + '.png')
                cv2.imencode('.png', image)[1].tofile(image_path)
                rows.append(dict(id=sample['id'], participant=sample['participant'], frame_index=sample['frame_index'],
                                 image_path=str(image_path), annotations=annotations(sample), **model.predict(image, .01)))
            trials = []
            for threshold in THRESHOLDS:
                candidates = filtered(rows, threshold)
                trials.append(dict(confidence=threshold, summary=evaluate_predictions(
                    candidates, {r['id']: r['annotations'] for r in candidates})))
            save(batch / 'busca_confianca.json', trials)
            save(batch / 'predicoes_brutas.json', rows)
            confidence = best_confidence(trials)['confidence']
            rows = filtered(rows, confidence)
        else:
            for video in inventory['videos']:
                if video['split'] != args.phase:
                    continue
                writer = PlayableWriter(batch / f'yolo__video_{video["participant"]}.mp4',
                                        (video['width'] * 2, video['height'] + 36), video['fps'])
                for frame, frames, local, _ in stream_windows(video, 1):
                    annotation = video['annotations'][frame]
                    verify_artifacts({annotation['path']: annotation['sha256']})
                    sources[annotation['path']] = annotation['sha256']
                    truth = [[c, (x - w / 2) * video['width'], (y - h / 2) * video['height'], w * video['width'], h * video['height']]
                             for c, x, y, w, h in read_annotations(Path(annotation['path']))]
                    image = frames[local]
                    visual = frame % 100 == 0 or frame == video['frame_count'] - 1
                    image_path = targets / f'{video["participant"]}_{frame}.png'
                    if visual:
                        cv2.imencode('.png', image)[1].tofile(image_path)
                    row = dict(id=f'{video["participant"]}:{frame}', participant=video['participant'], frame_index=frame,
                               annotations=truth, image_path=str(image_path) if visual else None, visual_sample=visual,
                               **model.predict(image, confidence))
                    rows.append(row)
                    writer.add(comparison(image, row, f'YOLO {args.condition} quadro {frame}'))
                media.append(writer.close(video['frame_count']))
        truth = {r['id']: r['annotations'] for r in rows}
        summary = evaluate_predictions(rows, truth)
        save(batch / 'predicoes_yolo.json', rows)
        save(batch / 'resumo.json', summary)
        save(batch / 'sensibilidade.json', evaluate_sensitivity(rows))
        save(batch / 'midias.json', media)
        control = next(p for p in read(ROOT / 'resultados/modernos/yolo/indice.json')['panels'] if p['phase'] == args.phase)
        records = read(Path(control['batch']) / 'predicoes_yolo.json')
        if truth != {r['id']: r['annotations'] for r in records}:
            raise ValueError('comparison population mismatch against round0')
        save(batch / 'comparacao.json', [dict(
            track=CONTROL, condition='round0', path=control['batch'],
            prediction_sha256=digest(Path(control['batch']) / 'predicoes_yolo.json'),
            summary=evaluate_predictions(records, truth), sensitivity=evaluate_sensitivity(records))])
        generate_gallery(batch)
        verify_artifacts(sources)
        save(batch / 'congelamento.json', dict(
            phase=args.phase, condition=args.condition, confidence=confidence, weights_sha256=digest(weights),
            inventory_sha256=digest(INVENTORY), sources=sources, runtime=runtime_contract(args.condition)))
        save(batch / 'execucao.json', dict(status='computed_pending_visual_audit', samples=len(rows)))
        print(batch, flush=True)
    except Exception as error:
        save(batch / 'execucao.json', dict(status='failed', error=repr(error)))
        raise
    finally:
        clear_cache()


if __name__ == '__main__':
    main()
