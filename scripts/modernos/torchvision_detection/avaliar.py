"""Selection/final panels of the Torchvision detectors under the unchanged project evaluator.

Phases (in this order, each requiring the previous freeze):
  selection_images  60 selection images; fixed grid; max F1, tie -> higher confidence
  selection         4 selection videos with the frozen confidence
  decide            cycle decision vs. the YOLO11s control on selection videos (saved before any final)
  final             4 final videos, once, with the cycle freeze; no re-tuning

Usage:
  python -m scripts.modernos.torchvision_detection.avaliar --model faster_rcnn --phase selection_images --training <dir>
  python -m scripts.modernos.torchvision_detection.avaliar --model faster_rcnn --phase selection --training <dir> --freeze <congelamento.json>
  python -m scripts.modernos.torchvision_detection.avaliar --phase decide
  python -m scripts.modernos.torchvision_detection.avaliar --model faster_rcnn --phase final --training <dir> --freeze <selection congelamento.json>
"""
import argparse
import importlib
import importlib.metadata
import json
from datetime import datetime, timezone
from pathlib import Path

import cv2

from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.imagens_temporais import comparison, generate_gallery
from scripts.analise.sensibilidade_individuos import evaluate_sensitivity
from scripts.modernos.yolo.avaliar import filtered
from scripts.modernos.yolo.dataset import INVENTORY, ROOT, digest, read, save, verify_artifacts

GRID = (.05, .1, .15, .2, .25, .3, .4, .5, .6, .7)
MODELS = {'faster_rcnn': 'algoritmos.modernos.faster_rcnn.detector',
          'ssdlite_mobilenet': 'algoritmos.modernos.ssdlite_mobilenet.detector'}
LABELS = {'yolo11s': 'YOLO11s (controle r1c01)', 'faster_rcnn': 'Faster R-CNN R50-FPN v2',
          'ssdlite_mobilenet': 'SSDLite-MobileNetV3'}
CONTROL = 'yolo11s'
YOLO_INDEX = ROOT / 'resultados/modernos/yolo/indice.json'
CYCLE = ROOT / 'resultados/modernos/comparacao_modernos/round0'
CYCLE_FREEZE = CYCLE / 'congelamento_ciclo.json'
DECISION_RULE = ('Nos 5.850 quadros dos videos de selecao, o modelo de maior F1 micro de individuos 0/2 e o candidato; '
                 'empate com o YOLO mantem o controle. Confianca de cada novo modelo escolhida nas 60 imagens de '
                 'selecao (maior F1, empate -> maior confianca). Congelado antes de qualquer inferencia final.')
CODE = ('algoritmos/modernos/torchvision_common.py', 'algoritmos/modernos/faster_rcnn/detector.py',
        'algoritmos/modernos/ssdlite_mobilenet/detector.py', 'scripts/modernos/torchvision_detection/avaliar.py',
        'scripts/analise/avaliacao_temporal.py', 'scripts/analise/avaliacao_individuos.py',
        'scripts/analise/avaliacao_deteccao.py', 'scripts/temporais/frames.py', 'scripts/temporais/inventario.py',
        'scripts/temporais/videos.py')


def f1_of(summary) -> float:
    value = summary['aggregate']['por_grupo']['individuos']['f1']
    return 0. if value is None else value


def choose_confidence(trials: list) -> dict:
    """Plan section 5.1: highest F1 on the 60 selection images; tie -> higher confidence."""
    return max(trials, key=lambda t: (f1_of(t['summary']), t['confidence']))


def decide(selection: dict, control: str = CONTROL) -> dict:
    """selection maps model -> F1 on selection videos (None when not evaluated)."""
    evaluated = {m: v for m, v in selection.items() if v is not None}
    if control not in evaluated:
        raise ValueError('control must be evaluated')
    best = max(evaluated, key=lambda m: (evaluated[m], m == control))
    winner = best if evaluated[best] > evaluated[control] else control
    return dict(winner=winner, promoted=winner != control, control=control, f1=selection, rule=DECISION_RULE,
                not_evaluated=sorted(m for m, v in selection.items() if v is None), no_further_tuning=True)


def check_complete(rows: list, expected: list):
    ids = [r['id'] for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != set(expected) or len(ids) != len(expected):
        raise ValueError('incomplete or duplicated prediction set')


def runtime_contract(model: str) -> dict:
    module = importlib.import_module(MODELS[model])
    versions = {}
    for name in ('torch', 'torchvision', 'numpy', 'scipy', 'opencv-python'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    contract = dict(inference=module.INFERENCE, architecture=module.ARCHITECTURE, matching_iou=.5,
                    code={p: digest(ROOT / p) for p in CODE}, versions=versions)
    # Normalize to the JSON form stored in congelamento.json (tuples become lists), so a
    # contract compares equal to its own saved copy.
    return json.loads(json.dumps(contract))


def verify_freeze(freeze: dict, phase: str, model: str, weights_sha256: str, inventory_sha256: str, runtime: dict):
    required = 'selection_images' if phase == 'selection' else 'selection'
    if freeze.get('phase') != required or freeze.get('model') != model:
        raise ValueError('freeze belongs to another phase or model')
    if freeze.get('weights_sha256') != weights_sha256 or freeze.get('inventory_sha256') != inventory_sha256:
        raise ValueError('weights or inventory changed after selection')
    if freeze.get('runtime') != runtime:
        raise ValueError('inference/evaluation contract changed after selection')
    if freeze.get('confidence') not in GRID:
        raise ValueError('unplanned confidence')


def require_cycle_freeze(path: Path, model: str, weights_sha256: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise ValueError('cycle decision must be frozen before any final inference')
    entry = read(path)['models'].get(model)
    if entry is None or entry['weights_sha256'] != weights_sha256:
        raise ValueError('model absent from the cycle freeze or weights changed')
    return entry


def training_weights(training: Path) -> Path:
    execution = read(Path(training) / 'execucao.json')
    if execution.get('status') != 'trained':
        raise ValueError('training not finished')
    weights = Path(execution['best_weights'])
    if digest(weights) != execution['best_weights_sha256']:
        raise ValueError('best weights changed after training')
    return weights


def output_dir(model: str, phase: str) -> Path:
    stamp = 'batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    return ROOT / 'resultados/modernos' / model / 'round0/r0c01' / phase / stamp


def evaluate(model: str, phase: str, training: Path, freeze_path: Path = None) -> Path:
    from scripts.temporais.executar import annotations
    from scripts.temporais.frames import clear_cache, read_window
    from scripts.temporais.inventario import read_annotations
    from scripts.temporais.videos import PlayableWriter, stream_windows
    weights = training_weights(training)
    weights_sha, inventory_sha, runtime = digest(weights), digest(INVENTORY), runtime_contract(model)
    locked = read(freeze_path) if freeze_path else None
    if phase != 'selection_images':
        if locked is None:
            raise ValueError('--freeze is mandatory after selection_images')
        verify_freeze(locked, phase, model, weights_sha, inventory_sha, runtime)
        verify_artifacts(locked['sources'])
    cycle = None
    if phase == 'final':
        cycle = require_cycle_freeze(CYCLE_FREEZE, model, weights_sha)
        if cycle['confidence'] != locked['confidence']:
            raise ValueError('selection freeze differs from the cycle freeze')
        done = [b for b in (ROOT / 'resultados/modernos' / model / 'round0/r0c01/final').glob('batch__*')
                if (b / 'execucao.json').exists() and read(b / 'execucao.json')['status'] != 'failed']
        if done:
            raise ValueError(f'final already evaluated once: {done[0]}')
    confidence = locked['confidence'] if locked else min(GRID)
    batch = output_dir(model, phase)
    batch.mkdir(parents=True)
    targets = batch / 'alvos'
    targets.mkdir()
    inventory = read(INVENTORY)
    sources = {str(INVENTORY): inventory_sha, str(weights): weights_sha}
    detector = importlib.import_module(MODELS[model]).Detector(weights)
    save(batch / 'plano.json', dict(
        phase=phase, model=model, label=LABELS[model], round='round0', condition='r0c01', training=str(training),
        weights=str(weights), weights_sha256=weights_sha, inventory_sha256=inventory_sha, confidence=confidence,
        grid=GRID, historical_exposure=True, label_semantics='individual_only', runtime=runtime,
        freeze_sha256=digest(freeze_path) if freeze_path else None,
        cycle_freeze_sha256=digest(CYCLE_FREEZE) if phase == 'final' else None, rule=DECISION_RULE))
    rows, media, cap_frames = [], [], 0
    try:
        if phase == 'selection_images':
            expected = []
            for sample in inventory['samples']:
                if sample['split'] != 'selection':
                    continue
                verify_artifacts({sample['annotation_path']: sample['annotation_sha256']})
                sources[sample['annotation_path']] = sample['annotation_sha256']
                frames, local, _ = read_window(sample, 1)
                image = frames[local]
                image_path = targets / (sample['id'].replace(':', '_') + '.png')
                cv2.imencode('.png', image)[1].tofile(image_path)
                expected.append(sample['id'])
                rows.append(dict(id=sample['id'], participant=sample['participant'], frame_index=sample['frame_index'],
                                 image_path=str(image_path), annotations=annotations(sample),
                                 **detector.predict(image, .01)))
            check_complete(rows, expected)
            trials = [dict(confidence=c, summary=evaluate_predictions(filtered(rows, c), {r['id']: r['annotations'] for r in rows}))
                      for c in GRID]
            save(batch / 'busca_confianca.json', trials)
            save(batch / 'predicoes_brutas.json', rows)
            confidence = choose_confidence(trials)['confidence']
            rows = filtered(rows, confidence)
        else:
            expected = []
            for video in inventory['videos']:
                if video['split'] != phase:
                    continue
                writer = PlayableWriter(batch / f'{model}__video_{video["participant"]}.mp4',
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
                    key = f'{video["participant"]}:{frame}'
                    expected.append(key)
                    row = dict(id=key, participant=video['participant'], frame_index=frame, annotations=truth,
                               image_path=str(image_path) if visual else None, visual_sample=visual,
                               **detector.predict(image, confidence))
                    rows.append(row)
                    writer.add(comparison(image, row, f'{LABELS[model]} quadro {frame}'))
                media.append(writer.close(video['frame_count']))
            check_complete(rows, expected)
        cap_frames = sum(r['at_detection_cap'] for r in rows)
        truth = {r['id']: r['annotations'] for r in rows}
        summary = evaluate_predictions(rows, truth)
        save(batch / f'predicoes_{model}.json', rows)
        save(batch / 'resumo.json', summary)
        save(batch / 'sensibilidade.json', evaluate_sensitivity(rows))
        save(batch / 'midias.json', media)
        control = next(p for p in read(YOLO_INDEX)['panels'] if p['phase'] == phase)
        records = read(Path(control['batch']) / 'predicoes_yolo.json')
        if truth != {r['id']: r['annotations'] for r in records}:
            raise ValueError('comparison population mismatch against the YOLO control')
        save(batch / 'comparacao.json', [dict(model=CONTROL, path=control['batch'],
                                              prediction_sha256=digest(Path(control['batch']) / 'predicoes_yolo.json'),
                                              summary=evaluate_predictions(records, truth),
                                              sensitivity=evaluate_sensitivity(records))])
        generate_gallery(batch)
        verify_artifacts(sources)
        save(batch / 'congelamento.json', dict(phase=phase, model=model, confidence=confidence, weights_sha256=weights_sha,
                                               inventory_sha256=inventory_sha, sources=sources, runtime=runtime))
        save(batch / 'execucao.json', dict(status='computed_pending_visual_audit', samples=len(rows),
                                           frames_at_detection_cap=cap_frames, confidence=confidence,
                                           f1=f1_of(summary)))
        print(batch, 'F1', f1_of(summary), 'conf', confidence, 'cap', cap_frames, flush=True)
    except Exception as error:
        save(batch / 'execucao.json', dict(status='failed', error=repr(error)))
        raise
    finally:
        clear_cache()
    return batch


def freeze_cycle(selection_batches: dict) -> dict:
    """Read the frozen selection panels of the new models and the YOLO control; save the cycle decision."""
    if CYCLE_FREEZE.exists():
        raise ValueError('cycle decision already frozen')
    control = next(p for p in read(YOLO_INDEX)['panels'] if p['phase'] == 'selection')
    f1 = {CONTROL: f1_of(read(Path(control['batch']) / 'resumo.json'))}
    models = {}
    for model, batch in selection_batches.items():
        if batch is None:
            f1[model] = None
            continue
        batch = Path(batch)
        if read(batch / 'execucao.json')['status'] == 'failed':
            raise ValueError('failed selection panel')
        freeze = read(batch / 'congelamento.json')
        if freeze['phase'] != 'selection' or freeze['model'] != model:
            raise ValueError('wrong selection batch')
        summary = read(batch / 'resumo.json')
        f1[model] = f1_of(summary)
        models[model] = dict(selection_batch=str(batch), confidence=freeze['confidence'],
                             weights_sha256=freeze['weights_sha256'], freeze_sha256=digest(batch / 'congelamento.json'),
                             summary_sha256=digest(batch / 'resumo.json'))
    decision = dict(decide(f1), models=models, control_batch=control['batch'],
                    control_summary_sha256=digest(Path(control['batch']) / 'resumo.json'),
                    control_note='YOLO11s r1c01 = pesos round0, sem calibracao geometrica; nenhum retreino',
                    frozen_at=datetime.now(timezone.utc).isoformat(), final_used=False)
    CYCLE.mkdir(parents=True, exist_ok=True)
    save(CYCLE_FREEZE, decision)
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', choices=tuple(MODELS))
    parser.add_argument('--phase', choices=('selection_images', 'selection', 'decide', 'final'), required=True)
    parser.add_argument('--training', type=Path)
    parser.add_argument('--freeze', type=Path)
    parser.add_argument('--selection', action='append', default=[], help='model=batch (decide phase)')
    args = parser.parse_args()
    if args.phase == 'decide':
        batches = {m: None for m in MODELS}
        batches.update(dict(item.split('=', 1) for item in args.selection))
        print(json.dumps(freeze_cycle(batches), indent=2, ensure_ascii=False))
        return
    if not args.model or not args.training:
        parser.error('--model and --training are required')
    evaluate(args.model, args.phase, args.training.resolve(strict=True), args.freeze)


if __name__ == '__main__':
    main()
