"""Preserve and resume an interrupted round1 attempt."""
import argparse
import csv
import importlib.metadata
import shutil
from datetime import datetime, timezone
from pathlib import Path


def checkpoint_state(last: dict, best: dict, epochs: int) -> tuple[int, int, float]:
    start = last.get('epoch', -1) + 1
    best_epoch = best.get('epoch', -1) + 1
    if not 0 < best_epoch <= start < epochs or last.get('optimizer') is None:
        raise ValueError('checkpoint is finished or cannot resume')
    if best.get('best_fitness') != last.get('best_fitness'):
        raise ValueError('best checkpoint does not match last fitness')
    return start, best_epoch, float(last['best_fitness'])


def run(source: Path, check: bool = False):
    from scripts.modernos.yolo.dataset import ROOT, digest, read, save, verify_artifacts
    from scripts.modernos.yolo.round1 import MODELS, dataset_root
    import torch
    from ultralytics import YOLO
    from ultralytics.models.yolo.detect import DetectionTrainer

    source = source.resolve(strict=True)
    plan = read(source / 'plano.json')
    if source.parent != (MODELS / 'r1c02').resolve() or plan['condition'] != 'r1c02':
        raise ValueError('only the interrupted r1c02 attempt is supported')
    if (source / 'execucao.json').exists():
        raise ValueError('source already has an execution record')
    verify_artifacts({str(ROOT / n): h for n, h in plan['code'].items()})
    for name, version in plan['packages'].items():
        if importlib.metadata.version(name) != version:
            raise ValueError('package version changed: ' + name)
    data = dataset_root('r1c02') / 'manifesto.json'
    if digest(data) != plan['dataset_sha256']:
        raise ValueError('dataset manifest changed')
    manifest = read(data)
    verify_artifacts(manifest['sources'])
    verify_artifacts(manifest['artifacts'])
    original_hashes = {str(p): digest(p) for p in source.rglob('*') if p.is_file()}
    last = torch.load(source / 'treino/weights/last.pt', map_location='cpu', weights_only=False)
    best = torch.load(source / 'treino/weights/best.pt', map_location='cpu', weights_only=False)
    start, best_epoch, fitness = checkpoint_state(last, best, plan['config']['epochs'])
    for key, value in plan['config'].items():
        actual = last['train_args'].get(key)
        if str(actual) != str(value):
            raise ValueError('checkpoint configuration changed: ' + key)
    for checkpoint in (last, best):
        if not all(torch.isfinite(t).all().item() for t in checkpoint['ema'].state_dict().values()):
            raise ValueError('nonfinite checkpoint weights')
    with (source / 'treino/results.csv').open(encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    if int(float(rows[-1]['epoch'])) != start:
        raise ValueError('CSV and checkpoint epochs differ')
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    print(f'VERIFIED start_epoch={start + 1} best_epoch={best_epoch} fitness={fitness}', flush=True)
    if check:
        return
    destination = source.parent / ('batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    shutil.copytree(source, destination)
    output = destination / 'treino'
    plan['config'].update(project=str(destination))
    plan['resume'] = dict(source=str(source), source_hashes=original_hashes,
                          start_epoch=start + 1, best_epoch=best_epoch, best_fitness=fitness,
                          driver_sha256=digest(Path(__file__)),
                          limitation='RNG states are not fully saved; not bitwise uninterrupted equivalence')
    save(destination / 'plano.json', plan)
    save(destination / 'execucao.json', dict(status='resuming', source=str(source)))

    class PreservedResumeTrainer(DetectionTrainer):
        def check_resume(self, overrides):
            super().check_resume(overrides)
            self.args.project = str(destination)
            self.args.save_dir = str(output)
            self.args.name = 'treino'
            self.args.exist_ok = True

        def resume_training(self, checkpoint):
            super().resume_training(checkpoint)
            self.stopper.best_epoch = best_epoch
            self.stopper.best_fitness = fitness
            self.stopper.possible_stop = start - best_epoch >= self.stopper.patience - 1
            if self.start_epoch != start or self.save_dir != output:
                raise ValueError('resume state or output mismatch')

    del last, best
    try:
        YOLO(output / 'weights/last.pt').train(resume=True, trainer=PreservedResumeTrainer)
        verify_artifacts(original_hashes)
        weights = output / 'weights/best.pt'
        save(destination / 'execucao.json', dict(status='trained_pending_project_selection',
             weights=str(weights), weights_sha256=digest(weights), resumed_from=str(source)))
    except Exception as error:
        save(destination / 'execucao.json', dict(status='failed', error=repr(error), resumed_from=str(source)))
        raise
    print('TRAINED', destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    options = parser.parse_args()
    run(options.source, options.check)
