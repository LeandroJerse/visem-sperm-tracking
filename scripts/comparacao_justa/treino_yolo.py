"""YOLO11s training of one candidate of the fair comparison (called by redes.py).

Round0 recipe (scripts/modernos/yolo/treinar.py) with the plan candidate
changes: lr0 = base_lr x factor and the augmentation mapped directly to
ultralytics arguments (fliplr, flipud, hsv_v, scale, translate; mosaic, mixup,
cutmix, copy_paste, hsv_h, hsv_s, degrees, shear, perspective all 0); imgsz 1024,
batch 4, AdamW, seed 42, deterministic, AMP, ultralytics linear schedule over the
plan maximum (100 epochs) whether or not the candidate survives the rung.

Ultralytics' own mAP validation is disabled (val=False, validate/final_eval
replaced by no-ops), so last.pt keeps its optimizer state. After every epoch an
on_fit_epoch_end callback loads the just-saved last.pt through the existing
`algoritmos.modernos.yolo.detector.Detector`, predicts the internal-validation
frames at 0.01 and computes the project F1 over the plan grid; strict
improvements copy last.pt to best.pt; the rung epoch is copied to rung.pt
(full checkpoint, used to resume survivors). Ultralytics' own best.pt is
removed every epoch; last.pt is removed once the candidate is final.

Images: PNG pool (lossless) of the sampled frames under
resultados/datasets/comparacao_justa/pool/, written lazily from the frame
caches only for the fold's training/validation participants, labels class 0
normalized (original classes 0 and 2; class 1 dropped), with per-fold lists.
"""
import os
import shutil
import time
from pathlib import Path

import cv2
import numpy as np

from scripts.comparacao_justa import dados, redes
from scripts.modernos.yolo.dataset import convert_labels

ROOT = redes.ROOT
PRETRAINED = ROOT / 'algoritmos/modernos/yolo/pretreinados'
ROUND0_PRETRAIN = ROOT / 'algoritmos/modernos/yolo/modelos/round0/batch__20261026T190240706779Z/pretreino.json'
FIXED = dict(mosaic=0., mixup=0., cutmix=0., copy_paste=0., close_mosaic=0, hsv_h=0., hsv_s=0., degrees=0., shear=0.,
             perspective=0., device=0, seed=42, deterministic=True, optimizer='AdamW', cache=False, amp=True, plots=False,
             save=True, val=False, save_period=-1, exist_ok=False, verbose=False)


# ---------------------------------------------------------------- pool of images and labels

def image_path(pool: Path, participant: str, frame: int) -> Path:
    return pool / 'images' / participant / f'{participant}_frame_{frame}.png'


def label_path(pool: Path, participant: str, frame: int) -> Path:
    return pool / 'labels' / participant / f'{participant}_frame_{frame}.txt'


def label_text(participant: str, frame: int) -> str:
    rows = convert_labels(dados.read_labels(dados.label_path(participant, frame)))
    return '\n'.join(' '.join(map(str, row)) for row in rows)


def ensure_pool(pool: Path, fold: dict, items: list) -> int:
    """Write missing PNG/label pairs of the given items; every pair is recorded with hashes per participant."""
    redes.check_not_test(fold, {p for p, _ in items})
    reader, written = redes.FrameReader(fold), 0
    by_participant = {}
    for participant, frame in items:
        by_participant.setdefault(participant, []).append(frame)
    for participant, frames in by_participant.items():
        manifest_path = pool / 'manifesto' / f'{participant}.json'
        manifest = redes.read_json(manifest_path) if manifest_path.exists() else dict(
            participant=participant, video_sha256=dados.video_info(participant)['video_sha256'], frames={})
        changed = False
        for frame in frames:
            key = str(frame)
            image, label = image_path(pool, participant, frame), label_path(pool, participant, frame)
            if key in manifest['frames'] and image.exists() and label.exists():
                continue
            image.parent.mkdir(parents=True, exist_ok=True)
            label.parent.mkdir(parents=True, exist_ok=True)
            ok, encoded = cv2.imencode('.png', reader(participant, frame))
            if not ok:
                raise ValueError('PNG encoding failed')
            encoded.tofile(image)
            label.write_text(label_text(participant, frame), encoding='utf-8')
            manifest['frames'][key] = dict(image_sha256=redes.sha256(image), label_sha256=redes.sha256(label),
                                           annotation_sha256=redes.sha256(dados.label_path(participant, frame)))
            changed, written = True, written + 1
        if changed:
            redes.save_json(manifest_path, manifest)
    return written


def verify_pool(pool: Path, items: list) -> None:
    manifests = {}
    for participant, frame in items:
        manifest = manifests.setdefault(participant, redes.read_json(pool / 'manifesto' / f'{participant}.json'))
        entry = manifest['frames'][str(frame)]
        if redes.sha256(label_path(pool, participant, frame)) != entry['label_sha256']:
            raise ValueError(f'pool label changed: {participant}:{frame}')
        if redes.sha256(image_path(pool, participant, frame)) != entry['image_sha256']:
            raise ValueError(f'pool image changed: {participant}:{frame}')


def write_fixed(path: Path, text: str) -> None:
    """Lists and data.yaml derive from the frozen plan: written once, any later difference is an error."""
    if path.exists():
        if path.read_text(encoding='utf-8') != text:
            raise ValueError(f'{path} differs from the plan-derived content')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def data_yaml(ctx) -> Path:
    folder = ctx.pool / f'fold{ctx.number}'
    for split, items in (('train', ctx.train_items()), ('validation', ctx.validation_items())):
        write_fixed(folder / f'{split}.txt', '\n'.join(image_path(ctx.pool, p, i).as_posix() for p, i in items) + '\n')
    yaml = folder / 'data.yaml'
    write_fixed(yaml, f'path: "{ctx.pool.as_posix()}"\ntrain: fold{ctx.number}/train.txt\nval: fold{ctx.number}/validation.txt\n'
                      'names:\n  0: individuo\n')
    return yaml


def prepare(ctx) -> None:
    items = ctx.train_items() + ctx.validation_items()
    started = time.perf_counter()
    written = ensure_pool(ctx.pool, ctx.fold, items)
    verify_pool(ctx.pool, items)
    ctx.cache['data_yaml'] = data_yaml(ctx)
    print(f'yolo11s fold{ctx.number}: pool ready ({written} new pairs, {len(items)} verified, '
          f'{time.perf_counter() - started:.0f}s)', flush=True)


# ---------------------------------------------------------------- pretrained weights and configuration

def pretrained(ctx) -> dict:
    expected = redes.read_json(ROUND0_PRETRAIN)['sha256']
    path = PRETRAINED / 'yolo11s.pt'
    if redes.sha256(path) != expected:
        raise ValueError('pretrained yolo11s.pt differs from the round0 hash')
    return dict(path=redes.relative(path), sha256=expected, source=redes.relative(ROUND0_PRETRAIN))


def config(ctx, settings: dict) -> dict:
    recipe, augmentation = ctx.spec['recipe'], settings['augmentation']
    if recipe['optimizer'] != 'AdamW':
        raise ValueError('unexpected YOLO optimizer in the plan')
    seed = int(settings.get('seed', FIXED['seed']))  # 42 for the main runs; sementes.py sets other seeds
    return dict(FIXED, seed=seed, data=str(ctx.cache['data_yaml']), epochs=ctx.budget.max_epochs, patience=ctx.budget.max_epochs,
                imgsz=recipe['imgsz'], batch=recipe['batch'], workers=ctx.workers, lr0=settings['lr'],
                fliplr=augmentation['fliplr'], flipud=augmentation['flipud'], hsv_v=augmentation['hsv_v'],
                scale=augmentation['scale'], translate=augmentation['translate'], mosaic=augmentation['mosaic'],
                project=str(ctx.models / settings['id']), name='treino')


# ---------------------------------------------------------------- per-epoch project validation

def load_checkpoint(path: Path) -> dict:
    import torch
    return torch.load(path, map_location='cpu', weights_only=False)  # own ultralytics checkpoints only


def evaluate_weights(ctx, weights: Path) -> dict:
    import torch
    from algoritmos.modernos.yolo.detector import Detector
    detector = Detector(weights)
    try:
        return redes.evaluate_epoch(ctx, lambda images: [detector.predict(image, redes.FLOOR) for image in images])
    finally:
        del detector
        torch.cuda.empty_cache()


def copy_atomic(source: Path, destination: Path) -> None:
    temporary = destination.with_name(destination.name + '.copy')
    shutil.copyfile(source, temporary)
    redes.flush_to_disk(temporary)
    temporary.replace(destination)


class EpochHandler:
    """Ultralytics callbacks of one candidate run."""

    def __init__(self, ctx, settings: dict, phase: int, record, state: dict):
        self.ctx, self.settings, self.phase, self.record, self.state = ctx, settings, phase, record, state
        self.directory = ctx.models / settings['id']
        self.reason, self.epoch_started, self.train, self.steps = None, None, None, []

    def attach(self, model) -> None:
        model.add_callback('on_pretrain_routine_start', self.on_pretrain_routine_start)
        model.add_callback('on_train_epoch_start', self.on_train_epoch_start)
        model.add_callback('on_train_batch_end', self.on_train_batch_end)
        model.add_callback('on_train_epoch_end', self.on_train_epoch_end)
        model.add_callback('on_fit_epoch_end', self.on_fit_epoch_end)

    @staticmethod
    def on_pretrain_routine_start(trainer) -> None:
        trainer.validate = lambda: ({}, None)
        trainer.final_eval = lambda: None

    def on_train_epoch_start(self, trainer) -> None:
        self.epoch_started = time.perf_counter()
        self.step_mark, self.steps = time.perf_counter(), []

    def on_train_batch_end(self, trainer) -> None:
        mark = time.perf_counter()
        self.steps.append(mark - self.step_mark)
        self.step_mark = mark

    def on_train_epoch_end(self, trainer) -> None:
        self.train = dict(steps=len(self.steps), seconds=time.perf_counter() - self.epoch_started,
                          step_seconds_median=float(np.median(self.steps)), step_seconds_max=float(max(self.steps)),
                          losses=dict(zip(('box', 'cls', 'dfl'), [float(v) for v in trainer.tloss.cpu().tolist()])),
                          accumulate=trainer.accumulate, lr_end=dict(trainer.lr) if hasattr(trainer, 'lr') else None)
        if self.ctx.smoke:
            self.train['step_seconds'] = list(self.steps)

    def on_fit_epoch_end(self, trainer) -> None:
        epoch = trainer.epoch + 1
        if epoch != self.state['epochs_done'] + 1:
            raise ValueError(f'ultralytics epoch {epoch} after {self.state["epochs_done"]} recorded epochs')
        last = Path(trainer.last)
        register(self.ctx, self.settings, self.phase, self.record, self.state, last, self.train,
                 self.epoch_started)
        Path(trainer.best).unlink(missing_ok=True)
        self.reason = redes.stop_reason(self.state, self.ctx.budget, self.phase)
        if self.reason is not None:
            trainer.stop = True


def register(ctx, settings: dict, phase: int, record, state: dict, last: Path, train, started) -> None:
    directory = ctx.models / settings['id']
    epoch = state['epochs_done'] + 1
    evaluation = evaluate_weights(ctx, last)
    entry = dict(epoch=epoch, phase=phase, train=train, **evaluation, finished_at=redes.now(),
                 note=None if train else 'evaluated on resume: last.pt was saved but its validation was lost')
    entry['epoch_seconds'] = time.perf_counter() - started if started else evaluation['validation']['seconds']
    improved = redes.register_epoch(state, entry)
    if improved:
        redes.stage_best(directory, lambda path: shutil.copyfile(last, path), epoch)
    if epoch == ctx.budget.rung_epochs:
        copy_atomic(last, directory / 'rung.pt')
    record.write_history(state)
    if improved:
        redes.commit_best(directory, dict(f1=state['best']['f1'], confidence=state['best']['confidence']))
    record.epoch(state, entry)
    best = entry['best_of_grid']
    print(f'yolo11s fold{ctx.number} {settings["id"]} epoch {epoch} F1 {best["f1"]:.4f}@{best["confidence"]} '
          f'best {state["best"]["f1"]:.4f}@{state["best"]["epoch"]} {entry["epoch_seconds"]:.0f}s', flush=True)


# ---------------------------------------------------------------- candidate run

def run_candidate(ctx, settings: dict, phase: int, record) -> tuple:
    from ultralytics import YOLO, settings as ultralytics_settings
    directory = ctx.models / settings['id']
    last = directory / 'treino' / 'weights' / 'last.pt'
    rung = directory / 'rung.pt'
    state = redes.state_from_history(record.history())
    note = None
    if last.exists():
        checkpoint = load_checkpoint(last)
        saved_epochs, has_optimizer = checkpoint['epoch'] + 1, checkpoint.get('optimizer') is not None
        del checkpoint
        note = f'best weights: {redes.reconcile_best(directory, state)}'
        if state['epochs_done'] == saved_epochs - 1:
            register(ctx, settings, phase, record, state, last, None, None)
            note += f'; epoch {saved_epochs} validated on resume'
        elif state['epochs_done'] != saved_epochs:
            raise ValueError(f'{settings["id"]}: history has {state["epochs_done"]} epochs, last.pt {saved_epochs}')
        if not has_optimizer:
            if rung.exists() and load_checkpoint(rung)['epoch'] + 1 == saved_epochs:
                copy_atomic(rung, last)
                note += '; last.pt without optimizer replaced by rung.pt'
            elif redes.stop_reason(state, ctx.budget, phase) is None:
                raise ValueError(f'{settings["id"]}: last.pt has no optimizer state; refusing to resume')
    else:
        if state['epochs_done']:
            if rung.exists() and load_checkpoint(rung)['epoch'] + 1 == state['epochs_done']:
                last.parent.mkdir(parents=True, exist_ok=True)
                copy_atomic(rung, last)
                note = 'last.pt restored from rung.pt'
            elif redes.stop_reason(state, ctx.budget, phase) is None:
                raise ValueError(f'{settings["id"]}: epoch metrics exist without a checkpoint; refusing a silent restart')
        redes.reconcile_best(directory, state)
    if state['epochs_done'] >= ctx.budget.rung_epochs and not rung.exists():
        raise ValueError(f'{settings["id"]}: rung checkpoint missing')
    reason = redes.stop_reason(state, ctx.budget, phase)
    if reason is not None:
        return state, reason
    record.begin(phase, state, note)
    ultralytics_settings.update({'weights_dir': str(PRETRAINED)})
    handler = EpochHandler(ctx, settings, phase, record, state)
    if last.exists():
        model = YOLO(str(last))
        handler.attach(model)
        model.train(resume=True)
    else:
        if (directory / 'treino').exists():
            shutil.rmtree(directory / 'treino')  # a run that died before its first checkpoint
        model = YOLO(str(PRETRAINED / 'yolo11s.pt'))
        handler.attach(model)
        model.train(**config(ctx, settings))
    del model
    reason = handler.reason or redes.stop_reason(state, ctx.budget, phase)
    if reason is None:
        raise RuntimeError(f'{settings["id"]}: ultralytics returned after epoch {state["epochs_done"]} without a stop reason')
    return state, reason


def cleanup(ctx, settings: dict, status: str) -> None:
    """Final candidates keep best.pt and rung.pt; the ultralytics last/best copies are removed."""
    weights = ctx.models / settings['id'] / 'treino' / 'weights'
    for name in ('last.pt', 'best.pt'):
        (weights / name).unlink(missing_ok=True)


def check_loadable(ctx, weights: Path) -> None:
    from algoritmos.modernos.yolo.detector import Detector
    detector = Detector(weights)
    participant, frame = ctx.validation_items()[0]
    detector.predict(redes.FrameReader(ctx.fold)(participant, frame), redes.FLOOR)
