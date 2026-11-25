"""Stage 1 for classic and hybrid systems: candidate (and threshold) chosen on internal validation.

Classic: the 8 frozen candidate configurations are evaluated on the fold's
internal-validation frames (k1, alpha 1). Hybrid: 8 SVM candidates are fitted on
the fold's training frames and evaluated on its internal-validation frames over
the margin grid. Test participants are never read here.
Run with the project env `.venv` (scikit-learn version of the hybrid code).
"""
import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

from scripts.comparacao_justa import avaliacao, dados, plano

ROOT = dados.ROOT
CACHE = dados.CACHE
TRAINING = plano.OUTPUT / 'treino'
MODELS = ROOT / 'algoritmos/hibridos/modelos/comparacao_justa'


def sha256(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temporary.replace(path)


# ---------- hybrid proposal/feature records (fold-independent, cached) ----------

def hybrid_record_path(system: str, participant: str) -> Path:
    return CACHE / 'hibridos' / system / f'{participant}.joblib'


def build_hybrid_records(arguments) -> str:
    system, participant = arguments
    from algoritmos.comparacao_justa import hibrido
    path = hybrid_record_path(system, participant)
    if path.is_file():
        return 'cached'
    proposal = plano.load()['systems'][system]['proposal']
    raw = dados.frames(participant, 1)
    records = []
    for frame in dados.sampled_frames(participant):
        record = hibrido.make_record(np.ascontiguousarray(raw[frame]), proposal, dados.annotations(participant, frame))
        records.append(dict(record, group=participant, frame=frame))
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(records, path.with_suffix('.tmp'))
    path.with_suffix('.tmp').replace(path)
    return 'built'


# ---------- classic validation detections (cached per candidate/participant) ----------

def classic_path(system: str, candidate: str, participant: str) -> Path:
    return CACHE / 'classicos' / system / candidate / 'k1' / f'{participant}.joblib'


def build_classic(arguments) -> str:
    system, candidate, participant = arguments
    from algoritmos.comparacao_justa import classico
    path = classic_path(system, candidate, participant)
    if path.is_file():
        return 'cached'
    config = next(c for c in plano.load()['systems'][system]['candidates'] if c['id'] == candidate)['config']
    raw = dados.frames(participant, 1)
    output = []
    for frame in dados.sampled_frames(participant):
        boxes, labels = classico.detect(np.ascontiguousarray(raw[frame]), config)
        output.append(dict(frame=frame, boxes=boxes, labels=labels))
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(output, path.with_suffix('.tmp'))
    path.with_suffix('.tmp').replace(path)
    return 'built'


def classic_trial(arguments) -> dict:
    system, candidate, validation = arguments
    rows = []
    for participant in validation:
        for item in joblib.load(classic_path(system, candidate, participant)):
            rows.append(avaliacao.row(participant, item['frame'], item['boxes'], item['labels'], semantics='native_classes'))
    summary = avaliacao.summarize(rows)
    return dict(candidate=candidate, threshold=None, **{k: summary[k] for k in ('f1', 'tp', 'fp', 'fn', 'precision', 'recall')})


# ---------- hybrid fit + validation ----------

def hybrid_trial(arguments) -> dict:
    system, fold, candidate = arguments
    from algoritmos.comparacao_justa import hibrido
    plan = plano.load()
    fold_spec = plan['folds'][fold]
    spec = plan['systems'][system]
    options = next(c for c in spec['candidates'] if c['id'] == candidate)['svm']
    target = MODELS / system / f'fold{fold}' / f'{candidate}.joblib'
    started = time.time()
    if target.is_file():
        model = joblib.load(target)
    else:
        records = [r for p in fold_spec['train'] for r in joblib.load(hybrid_record_path(system, p))]
        model = hibrido.fit(records, options)
        model.update(system=system, fold=fold, candidate=candidate, proposal=spec['proposal'], plan_sha256=plan['sha256'])
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, target.with_suffix('.tmp'))
        target.with_suffix('.tmp').replace(target)
    fit_seconds = time.time() - started
    validation = [(p, r) for p in fold_spec['validation'] for r in joblib.load(hybrid_record_path(system, p))]
    margins = [hibrido.scores(r, model) for _, r in validation]
    trials = []
    for threshold in spec['threshold_grid']:
        rows = []
        for (participant, record), margin in zip(validation, margins):
            boxes, kept = hibrido.finalize(record, model, margin, threshold)
            rows.append(avaliacao.row(participant, record['frame'], boxes, [0] * len(boxes), kept))
        summary = avaliacao.summarize(rows)
        trials.append(dict(threshold=threshold, **{k: summary[k] for k in ('f1', 'tp', 'fp', 'fn', 'precision', 'recall')}))
    best = avaliacao.best_threshold(trials)
    return dict(candidate=candidate, options=options, model=str(target.relative_to(ROOT)), model_sha256=sha256(target),
                counts=model['counts'], fit_seconds=round(fit_seconds, 1), trials=trials, best=best)


def choose(candidates: list) -> dict:
    """Max F1; ties keep the lower candidate index."""
    return max(candidates, key=lambda c: (c['best']['f1'], -int(c['candidate'][1:])))


def run(workers: int, systems: list):
    plan = plano.load()
    validation_participants = sorted({p for f in plan['folds'] for p in f['validation']}, key=int)
    hybrids = [s for s in systems if plan['systems'][s]['kind'] == 'hybrid']
    classics = [s for s in systems if plan['systems'][s]['kind'] == 'classic']
    with ProcessPoolExecutor(workers) as pool:
        jobs = [(s, p) for s in hybrids for p in dados.participants()]
        for job, status in zip(jobs, pool.map(build_hybrid_records, jobs)):
            print('records', job, status, flush=True)
        jobs = [(s, c['id'], p) for s in classics for c in plan['systems'][s]['candidates'] for p in validation_participants]
        for job, status in zip(jobs, pool.map(build_classic, jobs)):
            print('classic', job, status, flush=True)
        for system in classics:
            for fold in plan['folds']:
                started = time.time()
                jobs = [(system, c['id'], fold['validation']) for c in plan['systems'][system]['candidates']]
                trials = list(pool.map(classic_trial, jobs))
                candidates = [dict(candidate=t['candidate'], best=t, trials=[t],
                                   source_id=next(c['source_id'] for c in plan['systems'][system]['candidates']
                                                  if c['id'] == t['candidate'])) for t in trials]
                chosen = choose(candidates)
                write_json(TRAINING / system / f"fold{fold['fold']}" / 'selecao.json', dict(
                    system=system, fold=fold['fold'], plan_sha256=plan['sha256'], kind='classic',
                    candidates=candidates, chosen=dict(candidate=chosen['candidate'], threshold=None,
                                                       val_f1=chosen['best']['f1']),
                    timing=dict(seconds=round(time.time() - started, 1)),
                    created_at=datetime.now(timezone.utc).isoformat()))
                print('selected', system, fold['fold'], chosen['candidate'], round(chosen['best']['f1'], 4), flush=True)
        for system in hybrids:
            for fold in plan['folds']:
                target = TRAINING / system / f"fold{fold['fold']}" / 'selecao.json'
                if target.is_file():
                    continue
                started = time.time()
                jobs = [(system, fold['fold'], c['id']) for c in plan['systems'][system]['candidates']]
                candidates = list(pool.map(hybrid_trial, jobs))
                chosen = choose(candidates)
                write_json(target, dict(
                    system=system, fold=fold['fold'], plan_sha256=plan['sha256'], kind='hybrid', candidates=candidates,
                    chosen=dict(candidate=chosen['candidate'], threshold=chosen['best']['threshold'],
                                val_f1=chosen['best']['f1'], model=chosen['model'], model_sha256=chosen['model_sha256']),
                    timing=dict(seconds=round(time.time() - started, 1)),
                    created_at=datetime.now(timezone.utc).isoformat()))
                print('selected', system, fold['fold'], chosen['candidate'], chosen['best']['threshold'],
                      round(chosen['best']['f1'], 4), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    parser.add_argument('--systems', default='limiar_classico,blobs_classico,watershed_classico,'
                                             'limiar_hibrido,blobs_hibrido,watershed_hibrido')
    args = parser.parse_args()
    run(args.workers, args.systems.split(','))


if __name__ == '__main__':
    main()
