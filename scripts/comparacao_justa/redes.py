"""Training and internal-validation selection of the three networks of the fair comparison.

Nested participant 5-fold cross-validation (scripts/comparacao_justa/plano.json):
per fold, 8 candidates (augmentation A0/A1 x lr factor) train on the sampled
frames of the 13 training participants; after every epoch the internal
validation participants are predicted at the floor confidence 0.01 and the
project individuals F1 (IoU >= 0.50, exclusive matching) is computed over the
plan confidence grid. Successive halving: all candidates train to the rung
epoch, the best two (best F1 among epochs 1..rung; tie -> lower candidate
index) continue to the plan maximum with patience counted across the rung.
The fold choice is the best survivor (tie -> lower candidate index, earlier epoch).
Test participants of the fold are never read here.

Usage (env .venv-yolo):
  python -m scripts.comparacao_justa.redes --system yolo11s --folds 0,1,2,3,4
  python -m scripts.comparacao_justa.redes --system faster_rcnn --folds 0,1,2,3,4
  python -m scripts.comparacao_justa.redes --system ssdlite_mobilenet --folds 0,1,2,3,4
  python -m scripts.comparacao_justa.redes --system faster_rcnn --smoke

Re-running the same command skips finished folds/candidates and resumes
interrupted candidates from their last full-state checkpoint (every resume is
recorded). --smoke runs a miniature halving (2 candidates, rung 1, maximum 2
epochs, 6 steps per epoch, 8 validation frames) in a temporary directory that
is deleted; only a technical log without weights is kept.
"""
import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
import platform
import shutil
import tempfile
import time
import traceback
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from scripts.comparacao_justa import dados, plano

ROOT = dados.ROOT
SYSTEMS = {'yolo11s': 'yolo', 'faster_rcnn': 'faster_rcnn', 'ssdlite_mobilenet': 'ssdlite_mobilenet'}
TRAINERS = {'yolo11s': 'scripts.comparacao_justa.treino_yolo',
            'faster_rcnn': 'scripts.comparacao_justa.treino_torchvision',
            'ssdlite_mobilenet': 'scripts.comparacao_justa.treino_torchvision'}
DETECTORS = {'yolo11s': 'algoritmos.modernos.yolo.detector', 'faster_rcnn': 'algoritmos.modernos.faster_rcnn.detector',
             'ssdlite_mobilenet': 'algoritmos.modernos.ssdlite_mobilenet.detector'}
RESULTS = plano.OUTPUT / 'treino'
POOL = ROOT / 'resultados/datasets/comparacao_justa/pool'
CONFERENCE = RESULTS / 'conferencia'
FLOOR = 0.01
INDIVIDUALS = (0, 2)
CODE = ('scripts/comparacao_justa/redes.py', 'scripts/comparacao_justa/treino_torchvision.py',
        'scripts/comparacao_justa/treino_yolo.py', 'scripts/comparacao_justa/dados.py', 'scripts/comparacao_justa/plano.py',
        'algoritmos/modernos/torchvision_common.py', 'algoritmos/modernos/faster_rcnn/detector.py',
        'algoritmos/modernos/ssdlite_mobilenet/detector.py', 'algoritmos/modernos/yolo/detector.py',
        'scripts/modernos/torchvision_detection/treinar.py', 'scripts/analise/avaliacao_temporal.py',
        'scripts/analise/avaliacao_individuos.py', 'scripts/analise/avaliacao_deteccao.py')
SMOKE = dict(rung_epochs=1, max_epochs=2, survivors=1, patience=20, candidates=('c00', 'c07'),
             train_frames=24, validation_frames=8)
FINAL_STATUS = ('stopped_rung', 'trained')


# ---------------------------------------------------------------- small utilities

def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def flush_to_disk(path) -> None:
    """fsync a written file before it is renamed over the committed one; without it a power loss
    can leave the renamed file zero-filled (seen on 27/11/2026)."""
    with Path(path).open('rb+') as stream:
        os.fsync(stream.fileno())


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    flush_to_disk(temporary)
    temporary.replace(path)


def relative(path) -> str:
    """Path relative to the repository (posix) when inside it; absolute otherwise (smoke)."""
    path = Path(path).resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def versions() -> dict:
    result = {}
    for name in ('torch', 'torchvision', 'ultralytics', 'numpy', 'opencv-python'):
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    result['python'] = platform.python_version()
    try:
        import torch
        result.update(cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version(),
                      gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
    except ImportError:
        pass
    return result


def code_hashes() -> dict:
    return {p: sha256(ROOT / p) if (ROOT / p).is_file() else None for p in CODE}


# ---------------------------------------------------------------- budget, context and the test guard

@dataclass(frozen=True)
class Budget:
    rung_epochs: int
    survivors: int
    max_epochs: int
    patience: int
    candidates: tuple = None
    train_frames: int = None
    validation_frames: int = None

    @classmethod
    def from_plan(cls, halving: dict):
        return cls(halving['rung_epochs'], halving['survivors'], halving['max_epochs'], halving['patience'])

    @classmethod
    def smoke(cls):
        return cls(**SMOKE)


def check_not_test(fold: dict, participants) -> None:
    """Refuse any access to the fold's test participants."""
    leaked = sorted({str(p) for p in participants} & {str(p) for p in fold['test']}, key=int)
    if leaked:
        raise PermissionError(f'test participants of fold {fold["fold"]} must not be read here: {leaked}')


def fold_participants(fold: dict, split: str) -> list:
    if split not in ('train', 'validation'):
        raise PermissionError(f'split {split!r} is not readable by the training code')
    participants = [str(p) for p in fold[split]]
    check_not_test(fold, participants)
    return participants


def spread(items: list, limit) -> list:
    """Evenly spaced subset (smoke only); the full list when limit is None."""
    if limit is None or limit >= len(items):
        return list(items)
    step = len(items) / limit
    return [items[int(i * step)] for i in range(limit)]


def fold_items(plan: dict, fold: dict, split: str, limit=None) -> list:
    """(participant, frame) pairs of the sampled frames of one split of the fold."""
    items = [(p, int(i)) for p in fold_participants(fold, split) for i in plan['frames'][p]['sampled']]
    return spread(items, limit)


class FrameReader:
    """Guarded access to the decoded frame caches; pickles without the memory maps."""

    def __init__(self, fold: dict):
        self.fold = dict(fold=fold['fold'], test=[str(p) for p in fold['test']])
        self._arrays = {}

    def __getstate__(self):
        return dict(fold=self.fold, _arrays={})

    def __call__(self, participant: str, frame: int):
        import numpy as np
        check_not_test(self.fold, [participant])
        if participant not in self._arrays:
            self._arrays[participant] = dados.frames(participant, 1)
        return np.ascontiguousarray(self._arrays[participant][frame])


def annotations(fold: dict, participant: str, frame: int) -> list:
    check_not_test(fold, [participant])
    return dados.annotations(participant, frame)


def individual_boxes(fold: dict, participant: str, frame: int) -> list:
    """Training targets: classes 0 and 2 as one class, XYXY pixels clipped to the frame; class 1 dropped."""
    info = dados.video_info(participant)
    width, height = info['width'], info['height']
    boxes = []
    for label, x, y, w, h in annotations(fold, participant, frame):
        if label not in INDIVIDUALS:
            continue
        x1, y1, x2, y2 = max(0., x), max(0., y), min(float(width), x + w), min(float(height), y + h)
        if x2 <= x1 or y2 <= y1:
            raise ValueError(f'degenerate target box {participant}:{frame}')
        boxes.append([x1, y1, x2, y2])
    return boxes


def candidate_settings(spec: dict, candidate: dict) -> dict:
    index = [c['id'] for c in spec['candidates']].index(candidate['id'])
    augmentation = dict(spec['augmentation'][candidate['augmentation']])
    if augmentation.get('mosaic', 0.) != 0. or set(augmentation) != {'fliplr', 'flipud', 'hsv_v', 'scale', 'translate', 'mosaic'}:
        raise ValueError('unexpected augmentation definition in the plan')
    return dict(id=candidate['id'], index=index, lr_factor=candidate['lr_factor'], lr=spec['recipe']['base_lr'] * candidate['lr_factor'],
                augmentation_id=candidate['augmentation'], augmentation=augmentation)


class GridEvaluator:
    """Project evaluator (unchanged) at every grid confidence; a persistent process pool spreads the grid points."""

    def __init__(self, grid: list, workers: int):
        self.grid, self.workers, self._pool = list(grid), workers, None

    def __call__(self, rows: list) -> list:
        from scripts.modernos.torchvision_detection.treinar import _trial
        rows = [dict(r, boxes=[b for b, s in zip(r['boxes'], r['scores']) if s >= min(self.grid)],
                     labels=[l for l, s in zip(r['labels'], r['scores']) if s >= min(self.grid)],
                     scores=[s for s in r['scores'] if s >= min(self.grid)]) for r in rows]
        if self.workers <= 1:
            return [_trial(rows, c) for c in self.grid]
        if self._pool is None:
            from concurrent.futures import ProcessPoolExecutor
            self._pool = ProcessPoolExecutor(max_workers=min(self.workers, len(self.grid)))
        return list(self._pool.map(_trial, [rows] * len(self.grid), self.grid))

    def close(self):
        if self._pool is not None:
            self._pool.shutdown()
            self._pool = None


@dataclass
class Context:
    system: str
    fold: dict
    plan: dict
    budget: Budget
    models: Path
    results: Path
    pool: Path
    workers: int
    evaluator: object
    smoke: bool = False
    cache: dict = field(default_factory=dict)

    @property
    def spec(self) -> dict:
        return self.plan['systems'][self.system]

    @property
    def number(self) -> int:
        return self.fold['fold']

    def train_items(self) -> list:
        return fold_items(self.plan, self.fold, 'train', self.budget.train_frames)

    def validation_items(self) -> list:
        return fold_items(self.plan, self.fold, 'validation', self.budget.validation_frames)

    def candidates(self) -> list:
        chosen = self.spec['candidates']
        if self.budget.candidates is not None:
            chosen = [c for c in chosen if c['id'] in self.budget.candidates]
        return [candidate_settings(self.spec, c) for c in chosen]


# ---------------------------------------------------------------- per-epoch state, halving and selection rules

def new_state() -> dict:
    return dict(epochs_done=0, best=None, history=[])


def state_from_history(history: list) -> dict:
    state = new_state()
    for record in history:
        register_epoch(state, dict(record))
    return state


def register_epoch(state: dict, record: dict) -> bool:
    """Append one epoch (1-based). Strict improvement only; ties keep the earlier epoch."""
    epoch = state['epochs_done'] + 1
    if record['epoch'] != epoch:
        raise ValueError(f'epoch {record["epoch"]} registered after {state["epochs_done"]}')
    best = record['best_of_grid']
    improved = state['best'] is None or best['f1'] > state['best']['f1']
    if improved:
        state['best'] = dict(epoch=epoch, **{k: best.get(k) for k in ('f1', 'confidence', 'tp', 'fp', 'fn', 'precision', 'recall')})
    record['improved'] = improved
    record['best_so_far'] = dict(epoch=state['best']['epoch'], f1=state['best']['f1'])
    state['history'].append(record)
    state['epochs_done'] = epoch
    return improved


def stop_reason(state: dict, budget: Budget, phase: int):
    """Phase 1 stops only at the rung; phase 2 at the maximum or by patience (epochs since the best >= patience)."""
    done = state['epochs_done']
    if done >= budget.max_epochs:
        return 'max_epochs'
    if phase == 1:
        return 'rung' if done >= budget.rung_epochs else None
    if state['best'] is not None and done - state['best']['epoch'] >= budget.patience:
        return 'patience'
    return None


def best_until(history: list, last_epoch: int) -> dict:
    """Best epoch among 1..last_epoch (strict improvement, earliest on ties)."""
    best = None
    for record in history:
        if record['epoch'] > last_epoch:
            break
        if best is None or record['best_of_grid']['f1'] > best['f1']:
            best = dict(epoch=record['epoch'], f1=record['best_of_grid']['f1'], confidence=record['best_of_grid']['confidence'])
    return best


def rank_candidates(histories: dict, order: list, rung_epochs: int) -> list:
    """Rank by best F1 among epochs 1..rung; ties -> lower candidate index."""
    ranking = []
    for index, cid in enumerate(order):
        history = histories[cid]
        if len(history) < rung_epochs or [r['epoch'] for r in history[:rung_epochs]] != list(range(1, rung_epochs + 1)):
            raise ValueError(f'candidate {cid} has not completed the rung')
        ranking.append(dict(id=cid, index=index, rung_best=best_until(history, rung_epochs)))
    ranking.sort(key=lambda r: (-r['rung_best']['f1'], r['index']))
    for rank, entry in enumerate(ranking, 1):
        entry['rank'] = rank
    return ranking


def choose_final(bests: dict, survivors: list, order: list) -> str:
    """Best survivor by F1; ties -> lower candidate index, then earlier epoch."""
    return min(survivors, key=lambda c: (-bests[c]['f1'], order.index(c), bests[c]['epoch']))


# ---------------------------------------------------------------- best-weights transaction

def stage_best(directory: Path, writer, epoch: int) -> None:
    """Write the new best weights next to the committed ones; committed only after the state is saved."""
    directory.mkdir(parents=True, exist_ok=True)
    writer(directory / 'best.pt.tmp')
    save_json(directory / 'best.json.staged', dict(epoch=epoch, staged_at=now()))


def commit_best(directory: Path, extra: dict = None) -> dict:
    staged = directory / 'best.pt.tmp'
    meta = read_json(directory / 'best.json.staged')
    flush_to_disk(staged)
    staged.replace(directory / 'best.pt')
    meta.update(extra or {}, sha256=sha256(directory / 'best.pt'), committed_at=now())
    save_json(directory / 'best.json', meta)
    (directory / 'best.json.staged').unlink()
    return meta


def reconcile_best(directory: Path, state: dict) -> str:
    """After a crash: commit staged weights that the saved state knows; drop staged weights of a lost epoch."""
    action = 'none'
    staged = directory / 'best.json.staged'
    if staged.exists():
        epoch = read_json(staged)['epoch']
        if state['best'] is not None and state['best']['epoch'] == epoch and (directory / 'best.pt.tmp').exists():
            commit_best(directory)
            action = 'committed_staged'
        else:
            (directory / 'best.pt.tmp').unlink(missing_ok=True)
            staged.unlink()
            action = 'dropped_staged'
    if state['best'] is not None:
        meta = directory / 'best.json'
        if not meta.exists() or read_json(meta)['epoch'] != state['best']['epoch'] or not (directory / 'best.pt').exists():
            raise ValueError(f'best weights in {directory} differ from the saved state (epoch {state["best"]["epoch"]})')
    return action


# ---------------------------------------------------------------- execution records

class CandidateRecord:
    """results/<system>/fold<f>/<candidate>/execucao.json and the metricas_epocas.json mirror."""

    def __init__(self, ctx: Context, settings: dict):
        self.ctx, self.settings = ctx, settings
        self.directory = ctx.results / settings['id']
        self.path = self.directory / 'execucao.json'
        self.data = read_json(self.path) if self.path.exists() else dict(
            system=ctx.system, fold=ctx.number, candidate=settings['id'], settings=settings, status='pending',
            plan_sha256=ctx.plan['sha256'], resumes=[], failures=[], phases={}, train_seconds=0., validation_seconds=0.,
            epoch_seconds=0.)

    @property
    def status(self) -> str:
        return self.data['status']

    def history(self) -> list:
        path = self.directory / 'metricas_epocas.json'
        return read_json(path) if path.exists() else []

    def write_history(self, state: dict) -> None:
        save_json(self.directory / 'metricas_epocas.json', state['history'])

    def begin(self, phase: int, state: dict, note: str = None) -> None:
        previous = self.data['status']
        if state['epochs_done'] > 0:
            kind = 'continuation_after_rung' if previous == 'rung_reached' and phase == 2 else 'interrupted_run'
            self.data['resumes'].append(dict(at=now(), phase=phase, from_epoch=state['epochs_done'], previous_status=previous,
                                             kind=kind, note=note))
        elif previous not in ('pending',):
            self.data['resumes'].append(dict(at=now(), phase=phase, from_epoch=0, previous_status=previous,
                                             kind='restart_before_first_checkpoint', note=note))
        self.data.setdefault('started_at', now())
        self.data['phases'].setdefault(str(phase), dict(started_at=now()))
        self.data.update(status='running', phase=phase, updated_at=now(), plan_sha256=self.ctx.plan['sha256'])
        self.save()

    def epoch(self, state: dict, record: dict) -> None:
        self.data['train_seconds'] += (record.get('train') or {}).get('seconds') or 0.
        self.data['validation_seconds'] += record['validation']['seconds']
        self.data['epoch_seconds'] += record['epoch_seconds']
        self.data.update(epochs_trained=state['epochs_done'], best=state['best'], updated_at=now())
        self.save()

    def finish(self, status: str, reason: str, state: dict, extra: dict = None) -> None:
        phase = str(self.data.get('phase', 1))
        self.data['phases'].setdefault(phase, {}).update(finished_at=now(), stop_reason=reason)
        self.data.update(status=status, stop_reason=reason, epochs_trained=state['epochs_done'], best=state['best'],
                         finished_at=now(), **(extra or {}))
        self.save()

    def fail(self, error: BaseException) -> None:
        kind = type(error).__name__
        self.data['failures'].append(dict(at=now(), kind=kind, error=repr(error)[:2000],
                                          traceback=traceback.format_exc()[-4000:], phase=self.data.get('phase')))
        self.data['status'] = 'interrupted' if isinstance(error, KeyboardInterrupt) else 'failed'
        self.save()

    def save(self) -> None:
        save_json(self.path, self.data)


def validation_rows(ctx: Context, predict_batch, batch_size: int = 8) -> tuple:
    """Predict the internal-validation frames at the floor confidence; rows carry the annotations for the grid."""
    reader = ctx.cache.setdefault('validation_reader', FrameReader(ctx.fold))
    items = ctx.cache.setdefault('validation_items', ctx.validation_items())
    truth = ctx.cache.setdefault('validation_annotations', {f'{p}:{i}': annotations(ctx.fold, p, i) for p, i in items})
    rows, started = [], time.perf_counter()
    for start in range(0, len(items), batch_size):
        chunk = items[start:start + batch_size]
        outputs = predict_batch([reader(p, i) for p, i in chunk])
        for (participant, frame), output in zip(chunk, outputs):
            rows.append(dict(id=f'{participant}:{frame}', participant=participant, frame_index=frame,
                             annotations=truth[f'{participant}:{frame}'], boxes=output['boxes'], labels=output['labels'],
                             scores=output['scores'], label_semantics='individual_only',
                             at_detection_cap=output.get('at_detection_cap', False)))
    return rows, time.perf_counter() - started


def evaluate_epoch(ctx: Context, predict_batch) -> dict:
    from scripts.modernos.torchvision_detection.treinar import grid_best
    rows, predict_seconds = validation_rows(ctx, predict_batch)
    started = time.perf_counter()
    trials = ctx.evaluator(rows)
    grid_seconds = time.perf_counter() - started
    return dict(grid=trials, best_of_grid=grid_best(trials),
                validation=dict(frames=len(rows), predict_seconds=predict_seconds, grid_seconds=grid_seconds,
                                seconds=predict_seconds + grid_seconds,
                                frames_at_detection_cap=sum(bool(r['at_detection_cap']) for r in rows),
                                detections_at_floor=sum(len(r['boxes']) for r in rows)))


# ---------------------------------------------------------------- fold orchestration

class FoldRecord:
    def __init__(self, ctx: Context, pretrained: dict):
        self.ctx = ctx
        self.path = ctx.results / 'execucao.json'
        invocation = dict(at=now(), host=platform.node(), versions=versions(), code=code_hashes(), workers=ctx.workers,
                          evaluator_workers=ctx.evaluator.workers)
        if self.path.exists():
            self.data = read_json(self.path)
            if self.data['plan_sha256'] != ctx.plan['sha256']:
                raise ValueError('plan changed since this fold started')
            if self.data['pretrained']['sha256'] != pretrained['sha256']:
                raise ValueError('pretrained weights changed since this fold started')
            invocation['resumed_from_status'] = self.data['status']
        else:
            self.data = dict(system=ctx.system, fold=ctx.number, participants={k: ctx.fold[k] for k in ('train', 'validation')},
                             test_participants_read=False, plan_sha256=ctx.plan['sha256'],
                             plan_file_sha256=sha256(plano.PLAN), budget=asdict(ctx.budget), pretrained=pretrained,
                             recipe=ctx.spec['recipe'], grid=ctx.spec['threshold_grid'], floor_confidence=FLOOR,
                             frames=dict(train=len(ctx.train_items()), validation=len(ctx.validation_items())),
                             started_at=now(), invocations=[], smoke=ctx.smoke)
        self.data['invocations'].append(invocation)
        self.data.update(status='running', updated_at=now())
        self.save()

    def save(self):
        save_json(self.path, self.data)


def run_phase(ctx: Context, trainer, settings: dict, phase: int) -> None:
    record = CandidateRecord(ctx, settings)
    finished = {1: ('rung_reached', 'stopped_rung', 'trained'), 2: ('trained',)}[phase]
    if record.status in finished:
        return
    if phase == 1 and record.data.get('phase') == 2:
        return
    try:
        state, reason = trainer.run_candidate(ctx, settings, phase, record)
    except BaseException as error:
        record.fail(error)
        raise
    if phase == 1:
        record.finish('rung_reached', reason, state)
    else:
        record.finish('trained', reason, state)
        trainer.cleanup(ctx, settings, 'trained')


def run_fold(ctx: Context, trainer) -> dict:
    selection_path = ctx.results / 'selecao.json'
    if selection_path.exists():
        selection = read_json(selection_path)
        if selection['plan_sha256'] != ctx.plan['sha256']:
            raise ValueError('existing selection belongs to another plan')
        print(f'{ctx.system} fold{ctx.number}: already selected ({selection["chosen"]["candidate"]})', flush=True)
        return selection
    pretrained = trainer.pretrained(ctx)
    fold_record = FoldRecord(ctx, pretrained)
    started = time.perf_counter()
    try:
        trainer.prepare(ctx)
        settings = ctx.candidates()
        order = [s['id'] for s in settings]
        for entry in settings:
            run_phase(ctx, trainer, entry, 1)
        records = {s['id']: CandidateRecord(ctx, s) for s in settings}
        ranking = rank_candidates({c: r.history() for c, r in records.items()}, order, ctx.budget.rung_epochs)
        survivors = [r['id'] for r in ranking[:ctx.budget.survivors]]
        halving = dict(ranking=ranking, survivors=survivors, rule='best F1 among epochs 1..rung; tie -> lower candidate index')
        if 'halving' in fold_record.data and fold_record.data['halving']['survivors'] != survivors:
            raise ValueError('halving decision differs from the recorded one')
        fold_record.data['halving'] = halving
        fold_record.save()
        for entry in settings:
            record = records[entry['id']]
            if entry['id'] not in survivors and record.status == 'rung_reached':
                record.finish('stopped_rung', 'not_selected_at_rung', state_from_history(record.history()))
                trainer.cleanup(ctx, entry, 'stopped_rung')
            elif entry['id'] in survivors and record.status == 'stopped_rung':
                raise ValueError(f'survivor {entry["id"]} was marked stopped at the rung')
        for entry in settings:
            if entry['id'] in survivors:
                run_phase(ctx, trainer, entry, 2)
        selection = build_selection(ctx, settings, ranking, survivors, fold_record, time.perf_counter() - started)
        weights = Path(selection['chosen']['weights'])
        trainer.check_loadable(ctx, weights if weights.is_absolute() else ROOT / weights)
        save_json(selection_path, selection)
        fold_record.data.update(status='trained', finished_at=now(), chosen=selection['chosen'])
        fold_record.save()
        print(f'{ctx.system} fold{ctx.number}: chosen {selection["chosen"]}', flush=True)
        return selection
    except BaseException as error:
        fold_record.data.update(status='interrupted' if isinstance(error, KeyboardInterrupt) else 'failed',
                                error=repr(error)[:2000], updated_at=now())
        fold_record.save()
        raise


def build_selection(ctx: Context, settings: list, ranking: list, survivors: list, fold_record: FoldRecord, seconds: float) -> dict:
    order = [s['id'] for s in settings]
    by_rank = {r['id']: r for r in ranking}
    candidates, bests, timing = [], {}, dict(train_seconds=0., validation_seconds=0., epoch_seconds=0.)
    for entry in settings:
        record = CandidateRecord(ctx, entry)
        state = state_from_history(record.history())
        if record.status not in FINAL_STATUS:
            raise ValueError(f'candidate {entry["id"]} not finished: {record.status}')
        weights = ctx.models / entry['id'] / 'best.pt'
        meta = read_json(ctx.models / entry['id'] / 'best.json')
        if meta['epoch'] != state['best']['epoch'] or sha256(weights) != meta['sha256']:
            raise ValueError(f'best weights of {entry["id"]} differ from the history')
        bests[entry['id']] = state['best']
        for key in timing:
            timing[key] += record.data[key]
        candidates.append(dict(id=entry['id'], lr=entry['lr'], lr_factor=entry['lr_factor'], augmentation=entry['augmentation_id'],
                               augmentation_params=entry['augmentation'], epochs_trained=state['epochs_done'],
                               stop_reason=record.data.get('stop_reason'), status=record.status, best=state['best'],
                               rung_best=by_rank[entry['id']]['rung_best'], rank=by_rank[entry['id']]['rank'],
                               survivor=entry['id'] in survivors, weights_best=relative(weights), weights_sha256=meta['sha256'],
                               resumes=len(record.data['resumes'])))
    chosen = choose_final(bests, survivors, order)
    entry = next(c for c in candidates if c['id'] == chosen)
    return dict(system=ctx.system, fold=ctx.number, plan_sha256=ctx.plan['sha256'], plan_file_sha256=sha256(plano.PLAN),
                participants={k: ctx.fold[k] for k in ('train', 'validation')}, budget=asdict(ctx.budget),
                grid=ctx.spec['threshold_grid'], floor_confidence=FLOOR, candidates=candidates, survivors=survivors,
                chosen=dict(candidate=chosen, epoch=entry['best']['epoch'], confidence=entry['best']['confidence'],
                            val_f1=entry['best']['f1'], tp=entry['best']['tp'], fp=entry['best']['fp'], fn=entry['best']['fn'],
                            weights=entry['weights_best'], weights_sha256=entry['weights_sha256']),
                rules=dict(halving='best F1 among epochs 1..rung; tie -> lower candidate index',
                           epoch='strict improvement only (earliest epoch on ties)',
                           confidence='max F1 over the grid; tie -> higher confidence',
                           final='best survivor F1; tie -> lower candidate index, earlier epoch'),
                timing=dict(timing, fold_wall_seconds_this_invocation=seconds, started_at=fold_record.data['started_at'],
                            finished_at=now()),
                smoke=ctx.smoke, test_participants_read=False)


def make_context(system: str, number: int, plan: dict, budget: Budget, workers: int, evaluator, base: Path = None,
                 smoke: bool = False) -> Context:
    fold = plan['folds'][number]
    if fold['fold'] != number:
        raise ValueError('fold order differs from the plan')
    if base is None:
        models = ROOT / 'algoritmos/modernos' / SYSTEMS[system] / 'modelos/comparacao_justa' / f'fold{number}'
        results, pool = RESULTS / system / f'fold{number}', POOL
    else:
        models, results, pool = base / 'modelos' / f'fold{number}', base / 'resultados' / system / f'fold{number}', base / 'pool'
    return Context(system=system, fold=fold, plan=plan, budget=budget, models=models, results=results, pool=pool,
                   workers=workers, evaluator=evaluator, smoke=smoke)


# ---------------------------------------------------------------- commands

def run(system: str, folds: list, workers: int, evaluator_workers: int) -> None:
    plan = plano.load()
    trainer = importlib.import_module(TRAINERS[system])
    evaluator = GridEvaluator(plan['systems'][system]['threshold_grid'], evaluator_workers)
    try:
        for number in folds:
            ctx = make_context(system, number, plan, Budget.from_plan(plan['systems'][system]['halving']), workers, evaluator)
            run_fold(ctx, trainer)
    finally:
        evaluator.close()


def smoke(system: str, workers: int, evaluator_workers: int, keep: bool = False) -> dict:
    """Miniature halving on fold 0 in a temporary directory (deleted): <=18 training steps, 3 tiny validations."""
    import torch
    plan = plano.load()
    trainer = importlib.import_module(TRAINERS[system])
    evaluator = GridEvaluator(plan['systems'][system]['threshold_grid'], evaluator_workers)
    base = Path(tempfile.mkdtemp(prefix=f'smoke_{system}_'))
    log = dict(kind='smoke_test', system=system, started_at=now(), budget=SMOKE, workers=workers,
               evaluator_workers=evaluator_workers, temporary_dir=str(base), weights_kept=False,
               used_for_parameter_choice=False, versions=versions(), code=code_hashes(), plan_sha256=plan['sha256'])
    started = time.perf_counter()
    try:
        ctx = make_context(system, 0, plan, Budget.smoke(), workers, evaluator, base=base, smoke=True)
        torch.cuda.reset_peak_memory_stats()
        selection = run_fold(ctx, trainer)
        # Second invocation must skip everything (resume bookkeeping of a finished fold).
        run_fold(ctx, trainer)
        epochs = {}
        for entry in ctx.candidates():
            record = CandidateRecord(ctx, entry)
            epochs[entry['id']] = dict(status=record.status, resumes=record.data['resumes'],
                                       epochs=[dict(epoch=r['epoch'], train=r.get('train'), validation=r['validation'],
                                                    best_of_grid=r['best_of_grid'], epoch_seconds=r['epoch_seconds'])
                                               for r in record.history()])
        steps = [s for c in epochs.values() for e in c['epochs'] if e['train'] for s in e['train'].get('step_seconds', [])]
        validation = [e['validation'] for c in epochs.values() for e in c['epochs']]
        log.update(status='ok', selection=dict(chosen=selection['chosen'], survivors=selection['survivors'],
                                               ranking=[(c['id'], c['rank'], c['rung_best']) for c in selection['candidates']]),
                   candidates=epochs, total_steps=len(steps),
                   peak_cuda_memory_allocated_mb=torch.cuda.max_memory_allocated() / 2**20,
                   peak_cuda_memory_reserved_mb=torch.cuda.max_memory_reserved() / 2**20,
                   seconds=time.perf_counter() - started)
        log['estimate'] = estimate(ctx, plan, steps, validation)
    except BaseException as error:
        log.update(status='failed', error=repr(error), traceback=traceback.format_exc()[-4000:])
        raise
    finally:
        evaluator.close()
        log['finished_at'] = now()
        destination = CONFERENCE / f'smoke_{system}_{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}.json'
        save_json(destination, log)
        if not keep:
            shutil.rmtree(base, ignore_errors=True)
            log['temporary_dir_deleted'] = not base.exists()
            save_json(destination, log)
        print(json.dumps({k: log.get(k) for k in ('status', 'total_steps', 'peak_cuda_memory_reserved_mb', 'estimate')}, indent=1),
              destination, flush=True)
    return log


def estimate(ctx: Context, plan: dict, steps: list, validation: list) -> dict:
    """Projected epoch time on the real fold sizes from the smoke medians (rough; excludes start-up)."""
    import statistics
    steady = sorted(steps)[:max(1, len(steps) - 2)] if len(steps) > 4 else steps
    step = statistics.median(steady) if steady else None
    per_frame = statistics.median(v['predict_seconds'] / v['frames'] for v in validation)
    grid = statistics.median(v['grid_seconds'] for v in validation)
    sizes = [(len(fold_items(plan, f, 'train')), len(fold_items(plan, f, 'validation'))) for f in plan['folds']]
    train_frames = max(s[0] for s in sizes)
    validation_frames = max(s[1] for s in sizes)
    batch = ctx.spec['recipe']['batch']
    steps_per_epoch = -(-train_frames // batch)
    epoch = steps_per_epoch * step + validation_frames * per_frame if step else None
    halving = ctx.spec['halving']
    epochs_per_fold_max = len(ctx.spec['candidates']) * halving['rung_epochs'] + halving['survivors'] * (
        halving['max_epochs'] - halving['rung_epochs'])
    return dict(step_seconds_median=step, steps_per_epoch=steps_per_epoch, predict_seconds_per_frame=per_frame,
                validation_frames=validation_frames, grid_seconds_tiny_validation=grid,
                epoch_seconds_without_grid=epoch, epochs_per_fold_max=epochs_per_fold_max,
                hours_five_folds_max_without_grid=epoch * epochs_per_fold_max * 5 / 3600 if epoch else None,
                note='grid evaluation on the 444-frame validation not measured in the smoke (tiny validation only)')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--system', choices=sorted(SYSTEMS), required=True)
    parser.add_argument('--folds', default='0,1,2,3,4')
    parser.add_argument('--workers', type=int, default=4, help='training DataLoader workers')
    parser.add_argument('--eval-workers', type=int, default=6, help='processes for the confidence grid')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--keep-smoke', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    if args.smoke:
        smoke(args.system, args.workers, args.eval_workers, args.keep_smoke)
        return
    folds = [int(f) for f in args.folds.split(',')]
    if not folds or any(f not in range(5) for f in folds) or len(set(folds)) != len(folds):
        raise ValueError('folds must be distinct values in 0..4')
    run(args.system, folds, args.workers, args.eval_workers)


if __name__ == '__main__':
    main()
