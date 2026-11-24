"""Round0 training of the Torchvision detectors (one run per model, plan-materialized recipe).

Usage:
  python -m scripts.modernos.torchvision_detection.treinar --model faster_rcnn --smoke 20
  python -m scripts.modernos.torchvision_detection.treinar --model faster_rcnn
  python -m scripts.modernos.torchvision_detection.treinar --model faster_rcnn --resume <batch dir>

Checkpoint/early stopping use the project grouped 0/2 F1 on the internal
validation participants only (max over the fixed confidence grid). Selection and
final participants are never read here. Resume restores model, optimizer,
scheduler, patience, elapsed budget and RNG states; a weights-only file is refused.
"""
import argparse
import importlib
import importlib.metadata
import json
import math
import platform
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[3]
PLAN = Path(__file__).resolve().parent / 'plano.json'
CODE = ('algoritmos/modernos/torchvision_common.py', 'algoritmos/modernos/faster_rcnn/detector.py',
        'algoritmos/modernos/ssdlite_mobilenet/detector.py', 'scripts/modernos/torchvision_detection/dataset.py',
        'scripts/modernos/torchvision_detection/treinar.py', 'scripts/modernos/torchvision_detection/plano.json',
        'scripts/analise/avaliacao_temporal.py', 'scripts/analise/avaliacao_individuos.py',
        'scripts/analise/avaliacao_deteccao.py')
MAX_SMOKE_STEPS = 20


def sha256(path) -> str:
    import hashlib
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def stamp() -> str:
    return 'batch__' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def save_json(path, data):
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temporary.replace(path)


# ---------------------------------------------------------------- criterion

def grid_best(trials: list) -> dict:
    """Max F1 over the grid (undefined -> 0); tie takes the higher confidence."""
    best = max(trials, key=lambda t: (t['f1'] if t['f1'] is not None else 0., t['confidence']))
    return dict(best, f1=best['f1'] if best['f1'] is not None else 0.)


def initial_state() -> dict:
    return dict(next_epoch=0, best_epoch=None, best_f1=None, best_confidence=None, epochs_without_improvement=0,
                elapsed_seconds=0., last_epoch_seconds=None, stop_reason=None)


def register_epoch(state: dict, epoch: int, f1: float, confidence: float = None) -> dict:
    """Strict improvement updates the best epoch; ties keep the earlier one and count patience."""
    state = dict(state, next_epoch=epoch + 1)
    if state['best_f1'] is None or f1 > state['best_f1']:
        state.update(best_epoch=epoch, best_f1=f1, best_confidence=confidence, epochs_without_improvement=0)
    else:
        state['epochs_without_improvement'] += 1
    return state


def stop_reason(state: dict, recipe: dict):
    if state['next_epoch'] >= recipe['epochs']:
        return 'max_epochs'
    if state['epochs_without_improvement'] >= recipe['patience']:
        return 'early_stopping_patience'
    if state['elapsed_seconds'] >= recipe['budget_seconds']:
        return 'gpu_time_budget'
    if state['last_epoch_seconds'] and state['elapsed_seconds'] + state['last_epoch_seconds'] > recipe['budget_seconds']:
        return 'gpu_time_budget'
    return None


def optimizer_and_scheduler(model, recipe: dict):
    parameters = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.SGD(parameters, lr=recipe['lr'], momentum=recipe['momentum'],
                                weight_decay=recipe['weight_decay'])
    scheduler = torch.optim.lr_scheduler.MultiStepLR(optimizer, milestones=recipe['milestones'], gamma=recipe['gamma'])
    return optimizer, scheduler


def epoch_seed(seed: int, epoch: int) -> int:
    return seed * 1000 + epoch


def check_smoke_steps(steps: int) -> int:
    if not 0 < steps <= MAX_SMOKE_STEPS:
        raise ValueError(f'smoke test limited to {MAX_SMOKE_STEPS} steps')
    return steps


# ---------------------------------------------------------------- checkpoint

def _rng_state() -> dict:
    return dict(torch=torch.get_rng_state(), cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
                numpy=np.random.get_state(), python=random.getstate())


def save_checkpoint(path, model, optimizer, scheduler, state: dict, plan_sha256: str):
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    torch.save(dict(model=model.state_dict(), optimizer=optimizer.state_dict(), scheduler=scheduler.state_dict(),
                    state=state, plan_sha256=plan_sha256, rng=_rng_state(), saved_at=now()), temporary)
    temporary.replace(path)


def load_checkpoint(path, model, optimizer, scheduler, plan_sha256: str) -> dict:
    checkpoint = torch.load(path, map_location='cpu', weights_only=False)  # own files only
    missing = {'model', 'optimizer', 'scheduler', 'state', 'plan_sha256', 'rng'} - set(checkpoint)
    if missing:
        raise ValueError(f'incomplete checkpoint, refusing weights-only resume: {sorted(missing)}')
    if checkpoint['plan_sha256'] != plan_sha256:
        raise ValueError('plan changed since the checkpoint was written')
    model.load_state_dict(checkpoint['model'])
    optimizer.load_state_dict(checkpoint['optimizer'])
    scheduler.load_state_dict(checkpoint['scheduler'])
    rng = checkpoint['rng']
    torch.set_rng_state(rng['torch'])
    if rng['cuda'] is not None and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(rng['cuda'])
    np.random.set_state(rng['numpy'])
    random.setstate(rng['python'])
    return checkpoint['state']


# ---------------------------------------------------------------- runtime

def versions() -> dict:
    result = {}
    for name in ('torch', 'torchvision', 'numpy', 'scipy', 'opencv-python'):
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    result['python'] = platform.python_version()
    result['cuda'] = torch.version.cuda
    result['cudnn'] = torch.backends.cudnn.version()
    result['gpu'] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    return result


def load_plan() -> tuple:
    plan = json.loads(PLAN.read_text(encoding='utf-8'))
    if sha256(ROOT / plan['data']['manifest']) != plan['data']['manifest_sha256']:
        raise ValueError('training manifest differs from the plan')
    return plan, sha256(PLAN)


def build(model_name: str, plan: dict):
    module = importlib.import_module(plan['models'][model_name]['module'])
    if module.INFERENCE != plan['models'][model_name]['inference']:
        raise ValueError('detector inference limits differ from the plan')
    model = module.build_model(pretrained=True)
    provenance = model.pretrained_provenance
    if provenance['sha256'] != plan['models'][model_name]['weights_sha256']:
        raise ValueError('pretrained weights differ from the plan')
    return module, model, provenance


def to_device(images, targets, device):
    return [i.to(device) for i in images], [{k: v.to(device) for k, v in t.items()} for t in targets]


def loader(dataset, batch_size: int, seed: int, shuffle: bool):
    from scripts.modernos.torchvision_detection.dataset import collate
    generator = torch.Generator().manual_seed(seed)
    dataset.generator.manual_seed(seed)
    return torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=0,
                                       collate_fn=collate, generator=generator)


def train_steps(model, data, optimizer, device, warmup=None, limit=None) -> dict:
    model.train()
    totals, count, started, step_seconds = {}, 0, time.perf_counter(), []
    for step, (images, targets, _) in enumerate(data):
        if limit is not None and step >= limit:
            break
        step_started = time.perf_counter()
        images, targets = to_device(images, targets, device)
        losses = model(images, targets)
        loss = sum(losses.values())
        if not math.isfinite(loss.item()):
            raise FloatingPointError(f'non-finite loss at step {step}: { {k: v.item() for k, v in losses.items()} }')
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if warmup is not None:
            warmup.step()
        for key, value in losses.items():
            totals[key] = totals.get(key, 0.) + value.item()
        totals['loss'] = totals.get('loss', 0.) + loss.item()
        count += 1
        step_seconds.append(time.perf_counter() - step_started)
    return dict(losses={k: v / count for k, v in totals.items()}, steps=count, seconds=time.perf_counter() - started,
                step_seconds_median=float(np.median(step_seconds)), step_seconds_first=step_seconds[0],
                step_seconds_max=max(step_seconds))


@torch.inference_mode()
def predict_samples(model, samples, device, cap: int, batch_size: int = 8) -> list:
    from algoritmos.modernos.torchvision_common import to_project_output
    from scripts.modernos.torchvision_detection.dataset import read_image
    from scripts.temporais.executar import annotations
    model.eval()
    rows = []
    for start in range(0, len(samples), batch_size):
        chunk = samples[start:start + batch_size]
        outputs = model([read_image(s['image_path']).to(device) for s in chunk])
        for sample, output in zip(chunk, outputs):
            rows.append(dict(id=sample['id'], participant=sample['participant'], frame_index=sample['frame_index'],
                             annotations=annotations(sample),
                             **to_project_output(output, sample['width'], sample['height'], cap)))
    return rows


def _trial(rows: list, confidence: float) -> dict:
    """Project evaluator at one confidence (module-level so worker processes can run it)."""
    from scripts.analise.avaliacao_temporal import evaluate_predictions
    candidates = []
    for row in rows:
        keep = [i for i, s in enumerate(row['scores']) if s >= confidence]
        candidates.append(dict(row, boxes=[row['boxes'][i] for i in keep], labels=[row['labels'][i] for i in keep],
                               scores=[row['scores'][i] for i in keep]))
    individuals = evaluate_predictions(candidates, {r['id']: r['annotations'] for r in rows})['aggregate']['por_grupo']['individuos']
    return dict(confidence=confidence, f1=individuals['f1'], tp=individuals['tp'], fp=individuals['fp'],
                fn=individuals['fn'], precision=individuals['precisao'], recall=individuals['recall'])


def grid_trials(rows: list, grid: list, workers: int = 10) -> list:
    """Same evaluator per grid point; workers>1 only distributes the grid points over processes."""
    if workers <= 1:
        return [_trial(rows, confidence) for confidence in grid]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=min(workers, len(grid))) as pool:
        return list(pool.map(_trial, [rows] * len(grid), grid))


def provenance(model_name, plan, plan_sha, module, model, pretrained) -> dict:
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return dict(model=model_name, round=plan['round'], condition=plan['condition'], plan=plan, plan_sha256=plan_sha,
                architecture=module.ARCHITECTURE, inference=module.INFERENCE, pretrained=pretrained,
                parameters_total=sum(p.numel() for p in model.parameters()), parameters_trainable=trainable,
                code={p: sha256(ROOT / p) for p in CODE}, versions=versions(), host=platform.node(),
                final_used=False, selection_used=False, historically_exposed=True, created_at=now())


# ---------------------------------------------------------------- commands

def smoke(model_name: str, steps: int, reason: str = 'pre-conferencia tecnica'):
    """<=20 steps on training data; weights are never saved; only a technical log is kept."""
    check_smoke_steps(steps)
    from scripts.modernos.torchvision_detection.dataset import DetectionDataset
    plan, plan_sha = load_plan()
    recipe = plan['recipe']
    torch.manual_seed(recipe['seed'])
    device = torch.device('cuda')
    module, model, pretrained = build(model_name, plan)
    model.to(device)
    optimizer, _ = optimizer_and_scheduler(model, recipe)
    dataset = DetectionDataset('train', recipe['augmentation']['horizontal_flip'], recipe['seed'])
    torch.cuda.reset_peak_memory_stats()
    record = dict(kind='smoke_test', model=model_name, reason=reason, steps_requested=steps, plan_sha256=plan_sha, started_at=now(),
                  weights_saved=False, used_for_parameter_choice=False, versions=versions())
    try:
        result = train_steps(model, loader(dataset, recipe['batch_size'], epoch_seed(recipe['seed'], 0), True),
                             optimizer, device, limit=steps)
        sample_rows = predict_samples(model, dataset.samples[:8], device, module.INFERENCE['detections_per_img'])
        started = time.perf_counter()
        trials = grid_trials(sample_rows, recipe['grid'])
        record.update(status='ok', train=result, seconds_per_step=result['seconds'] / result['steps'],
                      peak_cuda_memory_mb=torch.cuda.max_memory_allocated() / 2**20,
                      inference_contract=dict(rows=len(sample_rows), detections=[len(r['boxes']) for r in sample_rows],
                                              at_cap=sum(r['at_detection_cap'] for r in sample_rows)),
                      grid_evaluation_seconds_8_frames=time.perf_counter() - started,
                      note='F1 deste ensaio e descartado; pesos nao salvos.', trials_discarded=len(trials))
    except torch.cuda.OutOfMemoryError as error:
        record.update(status='failed_oom', error=repr(error))
    finally:
        record['finished_at'] = now()
        destination = ROOT / 'resultados/modernos/conferencia_torchvision' / f'smoke_{model_name}_{stamp()[7:]}.json'
        destination.parent.mkdir(parents=True, exist_ok=True)
        save_json(destination, record)
        print(json.dumps({k: record.get(k) for k in ('status', 'seconds_per_step', 'peak_cuda_memory_mb')}), destination)
    del model


def train(model_name: str, resume: Path = None):
    from scripts.modernos.torchvision_detection.dataset import DetectionDataset
    plan, plan_sha = load_plan()
    recipe = plan['recipe']
    device = torch.device('cuda')
    torch.manual_seed(recipe['seed'])
    np.random.seed(recipe['seed'])
    random.seed(recipe['seed'])
    module, model, pretrained = build(model_name, plan)
    model.to(device)
    optimizer, scheduler = optimizer_and_scheduler(model, recipe)
    if resume:
        directory = Path(resume).resolve(strict=True)
        effective = json.loads((directory / 'plano_efetivo.json').read_text(encoding='utf-8'))
        if effective['model'] != model_name or effective['plan_sha256'] != plan_sha:
            raise ValueError('resume directory belongs to another model or plan')
        state = load_checkpoint(directory / 'last.pt', model, optimizer, scheduler, plan_sha)
        execution = json.loads((directory / 'execucao.json').read_text(encoding='utf-8'))
        if execution['status'] not in ('running', 'interrupted', 'failed'):
            raise ValueError(f'cannot resume a run with status {execution["status"]}')
        execution['resumes'].append(dict(at=now(), from_epoch=state['next_epoch'], previous_status=execution['status'],
                                         note='retomada na fronteira de epoca; epoca parcial interrompida e refeita com a mesma seed'))
    else:
        directory = ROOT / 'algoritmos/modernos' / model_name / 'modelos' / plan['round'] / plan['condition'] / stamp()
        directory.mkdir(parents=True)
        save_json(directory / 'plano_efetivo.json', provenance(model_name, plan, plan_sha, module, model, pretrained))
        state = initial_state()
        execution = dict(status='running', started_at=now(), resumes=[], failures=[])
    train_data = DetectionDataset('train', recipe['augmentation']['horizontal_flip'], recipe['seed'])
    validation = DetectionDataset('validation').samples
    metrics_path = directory / 'metricas_epocas.json'
    metrics = json.loads(metrics_path.read_text(encoding='utf-8')) if metrics_path.exists() else []
    metrics = [m for m in metrics if m['epoch'] < state['next_epoch']]
    cap = module.INFERENCE['detections_per_img']
    try:
        while (reason := stop_reason(state, recipe)) is None:
            epoch = state['next_epoch']
            execution.update(status='running', current_epoch=epoch, updated_at=now())
            save_json(directory / 'execucao.json', execution)
            started = time.perf_counter()
            data = loader(train_data, recipe['batch_size'], epoch_seed(recipe['seed'], epoch), True)
            warmup = None
            if epoch == recipe['warmup']['epoch']:
                iterations = min(1000, len(data) - 1)
                warmup = torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=recipe['warmup']['start_factor'],
                                                           total_iters=iterations)
            lr = optimizer.param_groups[0]['lr']
            result = train_steps(model, data, optimizer, device, warmup)
            scheduler.step()
            validation_started = time.perf_counter()
            rows = predict_samples(model, validation, device, cap)
            trials = grid_trials(rows, recipe['grid'])
            best = grid_best(trials)
            seconds = time.perf_counter() - started
            previous_best = state['best_epoch']
            state = register_epoch(state, epoch, best['f1'], best['confidence'])
            state['elapsed_seconds'] += seconds
            state['last_epoch_seconds'] = seconds
            if state['best_epoch'] == epoch and previous_best != epoch:
                torch.save(dict(model=model.state_dict(), epoch=epoch, f1=best['f1'], confidence=best['confidence'],
                                plan_sha256=plan_sha, model_name=model_name), directory / 'best.pt.tmp')
                (directory / 'best.pt.tmp').replace(directory / 'best.pt')
            metrics.append(dict(epoch=epoch, lr_start=lr, train=result, validation_seconds=time.perf_counter() - validation_started,
                                epoch_seconds=seconds, grid=trials, best_of_grid=best,
                                frames_at_detection_cap=sum(r['at_detection_cap'] for r in rows),
                                improved=state['best_epoch'] == epoch, state=dict(state)))
            save_json(metrics_path, metrics)
            save_checkpoint(directory / 'last.pt', model, optimizer, scheduler, state, plan_sha)
            print(f'{model_name} epoch {epoch} loss {result["losses"]["loss"]:.4f} F1 {best["f1"]:.4f}@{best["confidence"]} '
                  f'best {state["best_f1"]:.4f}@{state["best_epoch"]} {seconds:.0f}s total {state["elapsed_seconds"]/3600:.2f}h', flush=True)
        state['stop_reason'] = reason
        save_checkpoint(directory / 'last.pt', model, optimizer, scheduler, state, plan_sha)
        execution.update(status='trained', stop_reason=reason, finished_at=now(), state=state,
                         best_weights=str(directory / 'best.pt'), best_weights_sha256=sha256(directory / 'best.pt'),
                         converged_claim=False if reason == 'gpu_time_budget' else None)
        save_json(directory / 'execucao.json', execution)
        print('TRAINED', directory, reason, flush=True)
    except BaseException as error:
        kind = 'failed_oom' if isinstance(error, torch.cuda.OutOfMemoryError) else (
            'interrupted' if isinstance(error, KeyboardInterrupt) else 'failed')
        execution['failures'].append(dict(at=now(), kind=kind, error=repr(error), epoch=state['next_epoch']))
        execution['status'] = 'interrupted' if kind == 'interrupted' else 'failed'
        save_json(directory / 'execucao.json', execution)
        raise
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', choices=('faster_rcnn', 'ssdlite_mobilenet'), required=True)
    parser.add_argument('--smoke', type=int)
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--reason', default='pre-conferencia tecnica')
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    if args.smoke:
        smoke(args.model, args.smoke, args.reason)
    else:
        train(args.model, args.resume)


if __name__ == '__main__':
    main()
