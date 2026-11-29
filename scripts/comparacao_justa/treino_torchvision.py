"""Faster R-CNN v2 / SSDLite320 training of one candidate of the fair comparison (called by redes.py).

Recipe (plan systems.<name>.recipe): SGD momentum 0.9, weight decay 5e-4, batch 4,
linear warm-up over epoch 1 (start factor 0.001, at most 1000 iterations, as
references/detection), MultiStepLR [60, 80] x0.1 per epoch, AMP (autocast fp16
+ GradScaler), seed 42, official input transform of each builder. The schedule
always spans the plan maximum (100 epochs), so it does not depend on survival.

Augmentation (identical semantics to the YOLO mapping, see `augment`): random
scale U(1-s, 1+s) and translation U(-t, t) x image size about the image centre
(cv2.warpAffine, border 114), value-channel gain U(1-v, 1+v) via HSV LUT,
vertical flip, horizontal flip, in this order, as ultralytics applies them;
boxes are transformed by their 4 corners, clipped and kept with the ultralytics
box_candidates rule. Random numbers come from (seed, epoch, sample index), so a
resumed or multi-worker run draws the same augmentation.

Targets: classes 0 and 2 -> label 1 (foreground); class 1 dropped. Only the
fold's training/validation participants are read (redes.FrameReader guard).
"""
import importlib
import math
import random
import time
from pathlib import Path

import cv2
import numpy as np
import torch

from algoritmos.modernos.torchvision_common import bgr_to_tensor
from scripts.comparacao_justa import redes
from scripts.modernos.torchvision_detection.treinar import _rng_state

ROOT = redes.ROOT
MODULES = {'faster_rcnn': 'algoritmos.modernos.faster_rcnn.detector',
           'ssdlite_mobilenet': 'algoritmos.modernos.ssdlite_mobilenet.detector'}
ROUND0_PLAN = ROOT / 'scripts/modernos/torchvision_detection/plano.json'
RECIPE = dict(optimizer='SGD', momentum=0.9, weight_decay=5e-4, milestones=[60, 80], gamma=0.1, warmup_start_factor=0.001,
              warmup_max_iterations=1000, seed=42, amp=True, scheduler_step='per epoch',
              cudnn_benchmark=False, validation_batch=8, validation_precision='float32 (Detector inference path)')
BORDER = (114, 114, 114)
FOREGROUND = 1
VALIDATION_BATCH = 8


# ---------------------------------------------------------------- augmentation (pure functions)

def affine_matrix(width: int, height: int, scale: float, tx: float, ty: float) -> np.ndarray:
    """T @ R @ C as in ultralytics RandomPerspective (no rotation/shear/perspective): scale about the centre,
    then translate by (tx * width, ty * height)."""
    centre = np.eye(3, dtype=np.float32)
    centre[0, 2], centre[1, 2] = -width / 2, -height / 2
    rotation = np.eye(3, dtype=np.float32)
    rotation[0, 0] = rotation[1, 1] = scale
    translation = np.eye(3, dtype=np.float32)
    translation[0, 2], translation[1, 2] = (0.5 + tx) * width, (0.5 + ty) * height
    return translation @ rotation @ centre


def transform_boxes(boxes: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """XYXY boxes through an affine matrix using their four corners (ultralytics apply_bboxes)."""
    boxes = np.asarray(boxes, dtype=np.float64).reshape(-1, 4)
    n = len(boxes)
    if n == 0:
        return boxes
    corners = np.ones((n * 4, 3))
    corners[:, :2] = boxes[:, [0, 1, 2, 3, 0, 3, 2, 1]].reshape(n * 4, 2)
    xy = (corners @ matrix.T)[:, :2].reshape(n, 8)
    x, y = xy[:, [0, 2, 4, 6]], xy[:, [1, 3, 5, 7]]
    return np.stack([x.min(1), y.min(1), x.max(1), y.max(1)], 1)


def clip_boxes(boxes: np.ndarray, width: int, height: int) -> np.ndarray:
    boxes = boxes.copy()
    boxes[:, [0, 2]] = boxes[:, [0, 2]].clip(0, width)
    boxes[:, [1, 3]] = boxes[:, [1, 3]].clip(0, height)
    return boxes


def box_candidates(before: np.ndarray, after: np.ndarray, wh_thr=2, ar_thr=100, area_thr=0.1, eps=1e-16) -> np.ndarray:
    """ultralytics RandomPerspective.box_candidates with (N, 4) XYXY inputs."""
    w1, h1 = before[:, 2] - before[:, 0], before[:, 3] - before[:, 1]
    w2, h2 = after[:, 2] - after[:, 0], after[:, 3] - after[:, 1]
    aspect = np.maximum(w2 / (h2 + eps), h2 / (w2 + eps))
    return (w2 > wh_thr) & (h2 > wh_thr) & (w2 * h2 / (w1 * h1 + eps) > area_thr) & (aspect < ar_thr)


def random_affine(image: np.ndarray, boxes: np.ndarray, scale: float, tx: float, ty: float) -> tuple:
    height, width = image.shape[:2]
    matrix = affine_matrix(width, height, scale, tx, ty)
    if (matrix != np.eye(3)).any():
        image = cv2.warpAffine(image, matrix[:2], dsize=(width, height), borderValue=BORDER)
    boxes = np.asarray(boxes, dtype=np.float64).reshape(-1, 4)
    moved = clip_boxes(transform_boxes(boxes, matrix), width, height)
    keep = box_candidates(boxes * scale, moved)
    return image, moved[keep]


def value_gain(image: np.ndarray, gain: float) -> np.ndarray:
    """Value-channel multiplier (1 + gain) through the HSV LUT of ultralytics RandomHSV (hue/saturation unchanged)."""
    lut = np.clip(np.arange(0, 256, dtype=np.float64) * (gain + 1), 0, 255).astype(np.uint8)
    hue, saturation, value = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
    return cv2.cvtColor(cv2.merge((hue, saturation, cv2.LUT(value, lut))), cv2.COLOR_HSV2BGR)


def flip_vertical(image: np.ndarray, boxes: np.ndarray) -> tuple:
    flipped = boxes.copy()
    flipped[:, [1, 3]] = image.shape[0] - boxes[:, [3, 1]]
    return np.ascontiguousarray(image[::-1]), flipped


def flip_horizontal(image: np.ndarray, boxes: np.ndarray) -> tuple:
    flipped = boxes.copy()
    flipped[:, [0, 2]] = image.shape[1] - boxes[:, [2, 0]]
    return np.ascontiguousarray(image[:, ::-1]), flipped


def draw(params: dict, rng: np.random.Generator) -> dict:
    """All random numbers of one sample, always drawn in the same order."""
    return dict(scale=rng.uniform(1 - params['scale'], 1 + params['scale']),
                tx=rng.uniform(-params['translate'], params['translate']),
                ty=rng.uniform(-params['translate'], params['translate']),
                gain=rng.uniform(-1, 1) * params['hsv_v'],
                flipud=bool(rng.random() < params['flipud']), fliplr=bool(rng.random() < params['fliplr']))


def augment(image: np.ndarray, boxes, params: dict, rng: np.random.Generator) -> tuple:
    if params.get('mosaic', 0.) != 0.:
        raise ValueError('mosaic is not part of the plan')
    drawn = draw(params, rng)
    image, boxes = random_affine(image, boxes, drawn['scale'], drawn['tx'], drawn['ty'])
    if params['hsv_v']:
        image = value_gain(image, drawn['gain'])
    if drawn['flipud']:
        image, boxes = flip_vertical(image, boxes)
    if drawn['fliplr']:
        image, boxes = flip_horizontal(image, boxes)
    return image, boxes


# ---------------------------------------------------------------- data

class EpochSampler(torch.utils.data.Sampler):
    """Permutation seeded by (seed * 1000 + epoch); yields (epoch, index) so persistent workers know the epoch."""

    def __init__(self, size: int, seed: int):
        self.size, self.seed, self.epoch = size, seed, 1

    def set_epoch(self, epoch: int):
        self.epoch = epoch

    def __iter__(self):
        generator = torch.Generator().manual_seed(self.seed * 1000 + self.epoch)
        return iter([(self.epoch, i) for i in torch.randperm(self.size, generator=generator).tolist()])

    def __len__(self):
        return self.size


class TrainingDataset(torch.utils.data.Dataset):
    def __init__(self, fold: dict, items: list, targets: list, params: dict, seed: int):
        if len(items) != len(targets):
            raise ValueError('items/targets length mismatch')
        redes.check_not_test(fold, {p for p, _ in items})
        self.items, self.targets, self.params, self.seed = items, targets, params, seed
        self.reader = redes.FrameReader(fold)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, key):
        epoch, index = key
        participant, frame = self.items[index]
        rng = np.random.default_rng([self.seed, epoch, index])
        image, boxes = augment(self.reader(participant, frame), np.asarray(self.targets[index], np.float64).reshape(-1, 4),
                               self.params, rng)
        target = dict(boxes=torch.as_tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                      labels=torch.full((len(boxes),), FOREGROUND, dtype=torch.int64))
        return bgr_to_tensor(image), target, f'{participant}:{frame}'


def collate(batch):
    return tuple(zip(*batch))


def training_targets(ctx) -> tuple:
    if 'train_targets' not in ctx.cache:
        items = ctx.train_items()
        ctx.cache['train_targets'] = (items, [redes.individual_boxes(ctx.fold, p, i) for p, i in items])
    return ctx.cache['train_targets']


def seed_of(settings: dict) -> int:
    """Recipe seed (42) unless a seed-variance run sets settings['seed'] (scripts/comparacao_justa/sementes.py)."""
    return int(settings.get('seed', RECIPE['seed']))


def loader(ctx, settings: dict, workers: int):
    items, targets = training_targets(ctx)
    dataset = TrainingDataset(ctx.fold, items, targets, settings['augmentation'], seed_of(settings))
    sampler = EpochSampler(len(dataset), seed_of(settings))
    data = torch.utils.data.DataLoader(dataset, batch_size=ctx.spec['recipe']['batch'], sampler=sampler, num_workers=workers,
                                       collate_fn=collate, persistent_workers=workers > 0, pin_memory=True)
    return data, sampler


# ---------------------------------------------------------------- model, checkpoint

def module_for(system: str):
    return importlib.import_module(MODULES[system])


def expected_pretrained_sha(system: str) -> str:
    return redes.read_json(ROUND0_PLAN)['models'][system]['weights_sha256']


def pretrained(ctx) -> dict:
    module = module_for(ctx.system)
    provenance = module.pretrained_state(module.WEIGHTS, module.PRETRAINED)
    if provenance['sha256'] != expected_pretrained_sha(ctx.system):
        raise ValueError('pretrained weights differ from the recorded round0 hash')
    return dict(provenance, architecture=module.ARCHITECTURE, inference=module.INFERENCE, recipe=RECIPE)


def build(ctx, settings: dict):
    module = module_for(ctx.system)
    torch.manual_seed(seed_of(settings))
    np.random.seed(seed_of(settings))
    random.seed(seed_of(settings))
    model = module.build_model(pretrained=True)
    if model.pretrained_provenance['sha256'] != expected_pretrained_sha(ctx.system):
        raise ValueError('pretrained weights differ from the recorded round0 hash')
    model.to('cuda')
    parameters = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.SGD(parameters, lr=settings['lr'], momentum=RECIPE['momentum'], weight_decay=RECIPE['weight_decay'])
    scheduler = torch.optim.lr_scheduler.MultiStepLR(optimizer, milestones=RECIPE['milestones'], gamma=RECIPE['gamma'])
    scaler = torch.amp.GradScaler('cuda')
    return module, model, optimizer, scheduler, scaler


def identity(ctx, settings: dict) -> dict:
    extra = {'seed': seed_of(settings)} if 'seed' in settings else {}  # absent for the main runs: their checkpoints stay valid
    return dict(plan_sha256=ctx.plan['sha256'], system=ctx.system, fold=ctx.number, candidate=settings['id'], lr=settings['lr'],
                augmentation=settings['augmentation_id'], **extra)


def save_checkpoint(path: Path, model, optimizer, scheduler, scaler, state: dict, ctx, settings: dict) -> None:
    temporary = path.with_name(path.name + '.tmp')
    torch.save(dict(model=model.state_dict(), optimizer=optimizer.state_dict(), scheduler=scheduler.state_dict(),
                    scaler=scaler.state_dict(), state=state, identity=identity(ctx, settings), rng=_rng_state(),
                    saved_at=redes.now()), temporary)
    redes.flush_to_disk(temporary)
    temporary.replace(path)


def load_checkpoint(path: Path, model, optimizer, scheduler, scaler, ctx, settings: dict) -> dict:
    checkpoint = torch.load(path, map_location='cpu', weights_only=False)  # own full-state files only
    missing = {'model', 'optimizer', 'scheduler', 'scaler', 'state', 'identity', 'rng'} - set(checkpoint)
    if missing:
        raise ValueError(f'incomplete checkpoint, refusing to resume: {sorted(missing)}')
    if checkpoint['identity'] != identity(ctx, settings):
        raise ValueError(f'checkpoint identity differs: {checkpoint["identity"]}')
    model.load_state_dict(checkpoint['model'])
    optimizer.load_state_dict(checkpoint['optimizer'])
    scheduler.load_state_dict(checkpoint['scheduler'])
    scaler.load_state_dict(checkpoint['scaler'])
    rng = checkpoint['rng']
    torch.set_rng_state(rng['torch'])
    if rng['cuda'] is not None:
        torch.cuda.set_rng_state_all(rng['cuda'])
    np.random.set_state(rng['numpy'])
    random.setstate(rng['python'])
    return checkpoint['state']


def best_payload(model, ctx, settings: dict, epoch: int, best: dict) -> dict:
    """Loadable by the existing Detector classes (torch.load(...)['model'], weights_only=True)."""
    return dict(model=model.state_dict(), epoch=epoch, f1=float(best['f1']), confidence=float(best['confidence']),
                **identity(ctx, settings))


# ---------------------------------------------------------------- training

def train_epoch(model, data, optimizer, scaler, warmup, record_steps: bool, limit: int = None) -> dict:
    model.train()
    totals, count, seconds, started = {}, 0, [], time.perf_counter()
    for step, (images, targets, _) in enumerate(data):
        if limit is not None and step >= limit:
            break
        step_started = time.perf_counter()
        images = [i.to('cuda', non_blocking=True) for i in images]
        targets = [{k: v.to('cuda', non_blocking=True) for k, v in t.items()} for t in targets]
        with torch.autocast('cuda', dtype=torch.float16):
            losses = model(images, targets)
            loss = sum(losses.values())
        value = loss.item()
        if not math.isfinite(value):
            raise FloatingPointError(f'non-finite loss at step {step}: { {k: v.item() for k, v in losses.items()} }')
        optimizer.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        if warmup is not None:
            warmup.step()
        for key, item in losses.items():
            totals[key] = totals.get(key, 0.) + item.item()
        totals['loss'] = totals.get('loss', 0.) + value
        count += 1
        seconds.append(time.perf_counter() - step_started)
    result = dict(losses={k: v / count for k, v in totals.items()}, steps=count, seconds=time.perf_counter() - started,
                  step_seconds_median=float(np.median(seconds)), step_seconds_max=float(max(seconds)),
                  amp_scale=float(scaler.get_scale()))
    if record_steps:
        result['step_seconds'] = seconds
    return result


def predictor(module, model):
    detector = module.Detector.from_model(model, device='cuda')
    return lambda images: detector.predict_batch(images, redes.FLOOR)


def run_candidate(ctx, settings: dict, phase: int, record) -> tuple:
    directory = ctx.models / settings['id']
    directory.mkdir(parents=True, exist_ok=True)
    last = directory / 'last.pt'
    if not last.exists() and record.history():
        raise ValueError(f'{settings["id"]}: epoch metrics exist without a checkpoint; refusing a silent restart')
    module, model, optimizer, scheduler, scaler = build(ctx, settings)
    note = None
    if last.exists():
        state = load_checkpoint(last, model, optimizer, scheduler, scaler, ctx, settings)
        note = f'best weights: {redes.reconcile_best(directory, state)}'
        mirrored = record.history()
        if len(mirrored) != state['epochs_done']:
            note += f'; metrics mirror had {len(mirrored)} epochs, rewritten from the checkpoint ({state["epochs_done"]})'
    else:
        state = redes.new_state()
        redes.reconcile_best(directory, state)
    record.write_history(state)
    reason = redes.stop_reason(state, ctx.budget, phase)
    if reason is not None:
        del model, optimizer
        torch.cuda.empty_cache()
        return state, reason
    record.begin(phase, state, note)
    # cudnn.benchmark measured: no step-time gain, peak memory 3.6 -> 6.7 GB (train) and 3.7 -> 10.2 GB (validation).
    torch.backends.cudnn.benchmark = False
    data, sampler = loader(ctx, settings, ctx.workers)
    limit = 6 if ctx.smoke else None
    try:
        while (reason := redes.stop_reason(state, ctx.budget, phase)) is None:
            epoch = state['epochs_done'] + 1
            started = time.perf_counter()
            sampler.set_epoch(epoch)
            warmup = None
            if epoch == 1:
                steps = min(len(data), limit) if limit else len(data)
                warmup = torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=RECIPE['warmup_start_factor'],
                                                           total_iters=max(1, min(RECIPE['warmup_max_iterations'], steps - 1)))
            lr_start = optimizer.param_groups[0]['lr']
            train = train_epoch(model, data, optimizer, scaler, warmup, ctx.smoke, limit)
            scheduler.step()
            evaluation = redes.evaluate_epoch(ctx, predictor(module, model))
            torch.cuda.empty_cache()  # release validation blocks: keeps the reserved peak near the training peak
            entry = dict(epoch=epoch, phase=phase, lr_start=lr_start, lr_end=optimizer.param_groups[0]['lr'], train=train,
                         **evaluation, finished_at=redes.now())
            entry['epoch_seconds'] = time.perf_counter() - started
            improved = redes.register_epoch(state, entry)
            if improved:
                payload = best_payload(model, ctx, settings, epoch, state['best'])
                redes.stage_best(directory, lambda path: torch.save(payload, path), epoch)
            save_checkpoint(last, model, optimizer, scheduler, scaler, state, ctx, settings)
            if improved:
                redes.commit_best(directory, dict(f1=state['best']['f1'], confidence=state['best']['confidence']))
            record.write_history(state)
            record.epoch(state, entry)
            best = entry['best_of_grid']
            print(f'{ctx.system} fold{ctx.number} {settings["id"]} epoch {epoch} loss {train["losses"]["loss"]:.4f} '
                  f'F1 {best["f1"]:.4f}@{best["confidence"]} best {state["best"]["f1"]:.4f}@{state["best"]["epoch"]} '
                  f'{entry["epoch_seconds"]:.0f}s (train {train["seconds"]:.0f}s, val {evaluation["validation"]["seconds"]:.0f}s)',
                  flush=True)
    finally:
        del data
        del model, optimizer
        torch.cuda.empty_cache()
    return state, reason


def cleanup(ctx, settings: dict, status: str) -> None:
    """Full-state checkpoints are kept (resume/audit); nothing to remove for the Torchvision models."""


def prepare(ctx) -> None:
    training_targets(ctx)


def check_loadable(ctx, weights: Path) -> None:
    """The chosen weights must load through the existing Detector class and predict one validation frame."""
    module = module_for(ctx.system)
    detector = module.Detector(weights)
    participant, frame = ctx.validation_items()[0]
    detector.predict(redes.FrameReader(ctx.fold)(participant, frame), redes.FLOOR)
    del detector
    torch.cuda.empty_cache()
