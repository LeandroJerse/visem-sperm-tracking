"""YOLO round1: one-factor training contrasts against the round0 control.

Subcommands: dataset (two-class derivative), train --condition, decide.
Never reads the final partition; selection decides before any final inference.
"""
import argparse
import importlib.metadata
import os
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from scripts.modernos.yolo.dataset import OUTPUT, ROOT, digest, read, save, verify_artifacts
from scripts.temporais.inventario import read_annotations

ROUND0 = ROOT / 'algoritmos/modernos/yolo/modelos/round0/batch__20261026T190240706779Z'
MODELS = ROOT / 'algoritmos/modernos/yolo/modelos/round1'
RESULTS = ROOT / 'resultados/modernos/yolo_round1'
TWO_CLASSES = ROOT / 'resultados/datasets/yolo_individuos/cycle_20261116_duas_classes'
CLASS_MAPPING = {0: 0, 2: 1}  # original label -> derived class; clusters (1) are non-target
CONTROL = 'r1c01'
CONDITIONS = {
    'r1c01': dict(change={}, dataset='one_class', trained=False,
                  hypothesis='control: round0 weights, no new training'),
    'r1c02': dict(change=dict(mosaic=1.0, scale=0.5, close_mosaic=10), dataset='one_class', trained=True,
                  hypothesis='box regression overfits training participants; standard mosaic/scale augmentation'),
    'r1c03': dict(change={}, dataset='two_classes', trained=True,
                  hypothesis='small/pinhead class is diluted in the single class; separate derived classes'),
}
DECISION = ('On selection videos, the condition with the highest grouped 0/2 F1 strictly above the control '
            'is promoted; ties keep the control. Confidence of each condition is chosen on the 60 selection '
            'images with the round0 grid and tie-break. Frozen before any final inference.')
CODE = ('algoritmos/modernos/yolo/detector.py', 'algoritmos/modernos/yolo/detector_classes.py',
        'scripts/modernos/yolo/round1.py', 'scripts/modernos/yolo/avaliar_round1.py',
        'scripts/modernos/yolo/dataset.py')


def convert_two_classes(rows: list) -> list:
    """Map original labels 0 -> 0 (normal) and 2 -> 1 (small); drop clusters."""
    result = []
    for label, x, y, w, h in rows:
        if label not in (0, 1, 2):
            raise ValueError('invalid source class')
        if label in CLASS_MAPPING:
            result.append([CLASS_MAPPING[label], x, y, w, h])
    return result


def base_config() -> dict:
    """Round0 training configuration without run-specific paths."""
    config = dict(read(ROUND0 / 'plano.json')['config'])
    for key in ('data', 'project', 'name', 'exist_ok'):
        config.pop(key)
    return config


def condition_config(condition: str) -> dict:
    if not CONDITIONS[condition]['trained']:
        raise ValueError('control condition has no training configuration')
    return {**base_config(), **CONDITIONS[condition]['change']}


def dataset_root(condition: str) -> Path:
    return TWO_CLASSES if CONDITIONS[condition]['dataset'] == 'two_classes' else OUTPUT


def prepare_two_classes():
    """Derive the two-class dataset from the verified one-class one; originals untouched."""
    if (TWO_CLASSES / 'manifesto.json').exists():
        manifest = read(TWO_CLASSES / 'manifesto.json')
        verify_artifacts(manifest['artifacts'])
        print('DATASET VERIFIED', manifest['counts'], flush=True)
        return
    source = read(OUTPUT / 'manifesto.json')
    verify_artifacts(source['sources'])
    verify_artifacts(source['artifacts'])
    artifacts, samples, class_counts = {}, [], Counter()
    for sample in source['samples']:
        split = 'val' if sample['split'] == 'validation' else 'train'
        stem = Path(sample['image_path']).stem
        image = TWO_CLASSES / 'images' / split / (stem + '.png')
        label = TWO_CLASSES / 'labels' / split / (stem + '.txt')
        for path in (image, label):
            path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(sample['image_path'], image)
        except OSError:
            shutil.copyfile(sample['image_path'], image)
        if digest(image) != source['artifacts'][sample['image_path']]:
            raise ValueError('image differs from the verified derivative')
        converted = convert_two_classes(read_annotations(Path(sample['annotation_path'])))
        label.write_text('\n'.join(' '.join(map(str, row)) for row in converted), encoding='utf-8')
        class_counts.update(f'{split}:{row[0]}' for row in converted)
        artifacts[str(image)], artifacts[str(label)] = digest(image), digest(label)
        samples.append(dict(sample, image_path=str(image), label_path=str(label)))
    yaml_path = TWO_CLASSES / 'data.yaml'
    yaml_path.write_text(f'path: "{TWO_CLASSES.as_posix()}"\ntrain: images/train\nval: images/val\n'
                         'names:\n  0: normal\n  1: pequeno\n', encoding='utf-8')
    artifacts[str(yaml_path)] = digest(yaml_path)
    verify_artifacts(source['sources'])
    manifest = dict(schema=1, status='prepared', derived_from=str(OUTPUT / 'manifesto.json'),
                    derived_from_sha256=digest(OUTPUT / 'manifesto.json'), artifacts=artifacts, samples=samples,
                    counts=dict(Counter(s['split'] for s in samples)), class_boxes=dict(class_counts),
                    mapping={'0': 0, '2': 1, '1': None}, exclusions=source['exclusions'],
                    class_one_policy=source['class_one_policy'], historically_exposed=True)
    save(TWO_CLASSES / 'manifesto.json', manifest)
    print('PREPARED', manifest['counts'], manifest['class_boxes'], flush=True)


def train(condition: str, check: bool):
    data = dataset_root(condition)
    manifest = read(data / 'manifesto.json')
    verify_artifacts(manifest['artifacts'])
    config = condition_config(condition)
    changed = {k: v for k, v in config.items() if base_config().get(k) != v}
    if changed != CONDITIONS[condition]['change']:
        raise ValueError('condition must differ from round0 only by its declared change')
    import torch
    from ultralytics import YOLO, settings
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    print('GPU', torch.cuda.get_device_name(0), condition, manifest['counts'], changed, flush=True)
    if check:
        return
    pretrained = ROOT / 'algoritmos/modernos/yolo/pretreinados'
    settings.update({'weights_dir': str(pretrained)})
    expected = read(ROUND0 / 'pretreino.json')
    if digest(pretrained / 'yolo11s.pt') != expected['sha256']:
        raise ValueError('pretrained weights differ from round0')
    directory = MODELS / condition / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    directory.mkdir(parents=True)
    config = dict(config, data=str(data / 'data.yaml'), project=str(directory), name='treino', exist_ok=False)
    save(directory / 'plano.json', dict(
        model='yolo11s.pt', condition=condition, hypothesis=CONDITIONS[condition]['hypothesis'],
        changed_from_round0=changed, dataset=CONDITIONS[condition]['dataset'], config=config,
        code={name: digest(ROOT / name) for name in CODE}, dataset_sha256=digest(data / 'manifesto.json'),
        pretrained_sha256=expected['sha256'],
        packages={name: importlib.metadata.version(name) for name in ('torch', 'torchvision', 'ultralytics')},
        objective='Grouped individuals 0/2 F1 via project evaluator; library mAP for checkpoint selection only',
        final_used=False))
    try:
        YOLO(pretrained / 'yolo11s.pt').train(**config)
        weights = directory / 'treino/weights/best.pt'
        save(directory / 'execucao.json', dict(status='trained_pending_project_selection', weights=str(weights),
                                               weights_sha256=digest(weights)))
    except Exception as error:
        save(directory / 'execucao.json', dict(status='failed', error=repr(error)))
        raise
    print('TRAINED', directory, flush=True)


def decide(selection: dict, control: str = CONTROL) -> dict:
    """selection maps condition -> grouped F1 on selection videos."""
    best = max(selection, key=lambda c: (selection[c], c == control))
    winner = best if selection[best] > selection[control] else control
    return dict(winner=winner, promoted=winner != control, control=control, f1=selection, rule=DECISION,
                no_further_tuning=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('dataset')
    training = commands.add_parser('train')
    training.add_argument('--condition', choices=[c for c, v in CONDITIONS.items() if v['trained']], required=True)
    training.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.command == 'dataset':
        prepare_two_classes()
    else:
        train(args.condition, args.check)


if __name__ == '__main__':
    main()
