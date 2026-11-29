"""Seed-variance diagnostic of the fair comparison (plan 25/11/2026, "Orçamento de ajuste igual").

For each network, the candidate chosen on fold 1 (the fold whose test participants are
the historical final panel) is retrained with extra seeds (default 43 and 44; seed 42 is
the main run). Nothing else changes: same plan candidate, recipe, frames, rung (25 epochs)
and continuation to 100 epochs with patience 20 counted from the start (the treatment a
survivor of the successive halving receives). Epoch and confidence are chosen on the
fold's internal validation, exactly as in redes.py. The seed models are diagnostic only:
they never replace the fold-1 choice and are not used by stage 2, tracking or the
consolidation of the main comparison.

Commands:
  train  --systems ... --seeds 43,44 [--wait]   (env .venv-yolo, GPU)
  detect --systems ... --seeds 43,44            (env .venv-yolo, GPU) raw test detections, k1, floor 0.01
  test   --systems ... --seeds 43,44            (env .venv) raw track evaluation on the fold-1 test participants
Outputs: models under algoritmos/modernos/<net>/modelos/comparacao_justa/fold1_semente<s>/,
records under resultados/comparacao_justa/round0/treino/<net>/fold1_semente<s>/,
test summaries under resultados/comparacao_justa/round0/teste_sementes/<net>/semente<s>/resumo.json.
"""
import argparse
import importlib
import json
import time
from pathlib import Path

FOLD = 1
NETWORKS = ('ssdlite_mobilenet', 'yolo11s', 'faster_rcnn')
SMOKE = dict(base=None, frames=12)  # --smoke: temporary base directory and frames per test participant


def seed_names(system: str, seed: int):
    from scripts.comparacao_justa import redes
    if SMOKE['base'] is not None:
        return SMOKE['base'] / 'modelos' / f'semente{seed}', SMOKE['base'] / 'resultados' / f'semente{seed}'
    models = redes.ROOT / 'algoritmos/modernos' / redes.SYSTEMS[system] / 'modelos/comparacao_justa' / f'fold{FOLD}_semente{seed}'
    results = redes.RESULTS / system / f'fold{FOLD}_semente{seed}'
    return models, results


def main_choice(system: str, wait: bool) -> dict:
    """The fold-1 choice of the main run (its selecao.json); optionally wait until it exists."""
    from scripts.comparacao_justa import redes
    path = redes.RESULTS / system / f'fold{FOLD}' / 'selecao.json'
    while not path.is_file():
        if not wait:
            raise FileNotFoundError(f'{system}: fold {FOLD} has no selection yet ({path})')
        time.sleep(300)
    from scripts.comparacao_justa import plano
    selection = redes.read_json(path)
    if selection['plan_sha256'] != plano.load()['sha256']:
        raise ValueError(f'{system}: fold {FOLD} selection belongs to another plan')
    return selection['chosen']


def train_one(system: str, seed: int, workers: int, evaluator_workers: int, wait: bool) -> dict:
    from scripts.comparacao_justa import plano, redes
    if seed == 42:
        raise ValueError('seed 42 is the main run; use another seed')
    plan = plano.load()
    spec = plan['systems'][system]
    chosen = main_choice(system, wait)
    candidate = next(c for c in spec['candidates'] if c['id'] == chosen['candidate'])
    settings = dict(redes.candidate_settings(spec, candidate), seed=seed)
    models, results = seed_names(system, seed)
    summary_path = results / 'resultado.json'
    if summary_path.is_file():
        print(f'{system} seed {seed}: already trained', flush=True)
        return redes.read_json(summary_path)
    trainer = importlib.import_module(redes.TRAINERS[system])
    evaluator = redes.GridEvaluator(spec['threshold_grid'], evaluator_workers)
    budget = redes.Budget.smoke() if SMOKE['base'] is not None else redes.Budget.from_plan(spec['halving'])
    ctx = redes.Context(system=system, fold=plan['folds'][FOLD], plan=plan, budget=budget, models=models, results=results,
                        pool=redes.POOL, workers=workers, evaluator=evaluator)
    started = time.perf_counter()
    try:
        pretrained = trainer.pretrained(ctx)
        trainer.prepare(ctx)
        redes.run_phase(ctx, trainer, settings, 1)
        redes.run_phase(ctx, trainer, settings, 2)
    finally:
        evaluator.close()
    record = redes.CandidateRecord(ctx, settings)
    state = redes.state_from_history(record.history())
    weights = models / settings['id'] / 'best.pt'
    meta = redes.read_json(models / settings['id'] / 'best.json')
    if meta['epoch'] != state['best']['epoch'] or redes.sha256(weights) != meta['sha256']:
        raise ValueError(f'{system} seed {seed}: best weights differ from the history')
    trainer.check_loadable(ctx, weights)
    summary = dict(kind='seed_variance_diagnostic', system=system, fold=FOLD, seed=seed, main_seed=42,
                   candidate=settings['id'], settings=settings, main_choice=chosen, plan_sha256=plan['sha256'],
                   pretrained=pretrained, budget=dict(rung_epochs=budget.rung_epochs, max_epochs=budget.max_epochs,
                                                      patience=budget.patience),
                   epochs_trained=state['epochs_done'], stop_reason=record.data.get('stop_reason'), best=state['best'],
                   weights=redes.relative(weights), weights_sha256=meta['sha256'], resumes=len(record.data['resumes']),
                   train_seconds=record.data['train_seconds'], validation_seconds=record.data['validation_seconds'],
                   wall_seconds_this_invocation=time.perf_counter() - started, versions=redes.versions(),
                   code=redes.code_hashes() | {'scripts/comparacao_justa/sementes.py': redes.sha256(Path(__file__))},
                   test_participants_read=False, finished_at=redes.now())
    redes.save_json(summary_path, summary)
    print(f'{system} seed {seed}: best {state["best"]}', flush=True)
    return summary


def raw_path(system: str, seed: int, participant: str) -> Path:
    from scripts.comparacao_justa import deteccao
    if SMOKE['base'] is not None:
        return SMOKE['base'] / 'brutos' / f'semente{seed}' / f'{participant}__all.joblib'
    return deteccao.RAW / system / f'fold{FOLD}_semente{seed}' / 'k1' / f'{participant}__all.joblib'


def detect_one(system: str, seed: int) -> None:
    """Raw detections (floor 0.01, k1) of the seed model on every annotated frame of the fold-1 test participants."""
    import joblib
    import numpy as np
    from scripts.comparacao_justa import dados, deteccao, plano, redes
    _, results = seed_names(system, seed)
    summary = redes.read_json(results / 'resultado.json')
    module = importlib.import_module(deteccao.NETWORK_MODULES[system])
    detector = module.Detector(redes.ROOT / summary['weights'])
    for participant in plano.load()['folds'][FOLD]['test']:
        target = raw_path(system, seed, participant)
        if target.is_file():
            continue
        images = dados.frames(participant, 1)
        output, started = [], time.perf_counter()
        frames = dados.annotated_frames(participant)
        if SMOKE['base'] is not None:
            frames = frames[:SMOKE['frames']]
        for frame in frames:
            prediction = detector.predict(np.ascontiguousarray(images[frame]), deteccao.NETWORK_FLOOR)
            output.append(dict(frame=frame, boxes=np.asarray(prediction['boxes'], np.float32).reshape(-1, 4),
                               labels=np.zeros(len(prediction['boxes']), np.int8),
                               scores=np.asarray(prediction['scores'], np.float32)))
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(dict(system=system, fold=FOLD, seed=seed, k=1, participant=participant, frame_set='all',
                         seconds=time.perf_counter() - started, frames=output), target.with_suffix('.tmp'))
        target.with_suffix('.tmp').replace(target)
        print(f'{system} seed {seed}: raw {participant} {len(output)} frames', flush=True)


def test_one(system: str, seed: int) -> dict:
    """Raw track (k1, alpha 1, validation-chosen confidence) on the fold-1 test, same evaluator as estagio2.test."""
    import joblib
    from scripts.comparacao_justa import avaliacao, dados, estagio2, plano, redes
    base = SMOKE['base'] / 'teste' if SMOKE['base'] is not None else plano.OUTPUT / 'teste_sementes'
    target = base / system / f'semente{seed}' / 'resumo.json'
    if target.is_file():
        return redes.read_json(target)
    _, results = seed_names(system, seed)
    summary = redes.read_json(results / 'resultado.json')
    plan = plano.load()
    context = dict(kind='network', nms=None, semantics='individual_only')
    test = plan['folds'][FOLD]['test']
    raw = [(p, item) for p in test for item in joblib.load(raw_path(system, seed, p))['frames']]
    threshold = summary['best']['confidence']
    rows = estagio2.rows_for(context, raw, threshold, 1.0, None)
    for row in rows:
        row['annotations'] = avaliacao.annotations_for([row['id']])[row['id']]
    full = avaliacao.evaluate_predictions(rows, {r['id']: r['annotations'] for r in rows})
    group = full['aggregate']['por_grupo']['individuos']
    result = dict(kind='seed_variance_diagnostic', system=system, fold=FOLD, seed=seed, test=test, track='bruta',
                  setting=dict(k=1, alpha=1.0, threshold=threshold), validation_best=summary['best'],
                  f1=group['f1'], tp=group['tp'], fp=group['fp'], fn=group['fn'], precision=group.get('precisao'),
                  recall=group.get('recall'),
                  by_participant={p: {n: v['por_grupo']['individuos'][n] for n in ('tp', 'fp', 'fn', 'f1')}
                                  for p, v in full['by_participant'].items()},
                  aggregate=full['aggregate'], sensitivity=estagio2.evaluate_sensitivity(rows), frames=len(rows),
                  plan_sha256=plan['sha256'], created_at=redes.now(), source=redes.relative(results / 'resultado.json'))
    redes.save_json(target, result)
    print(f'{system} seed {seed}: test bruta F1 {group["f1"]:.4f}', flush=True)
    return result


def smoke(system: str, seed: int, workers: int, evaluator_workers: int) -> None:
    """train (smoke budget) -> detect (few frames) -> test, in a temporary directory; nothing persists."""
    import shutil
    import tempfile
    SMOKE['base'] = Path(tempfile.mkdtemp(prefix=f'smoke_sementes_{system}_'))
    try:
        summary = train_one(system, seed, workers, evaluator_workers, wait=False)
        detect_one(system, seed)
        result = test_one(system, seed)
        print(json.dumps(dict(status='ok', system=system, seed=seed, epochs=summary['epochs_trained'],
                              validation_best=summary['best'], test_frames=result['frames'], test_f1=result['f1'],
                              identity_seed=summary['settings']['seed'])), flush=True)
    finally:
        shutil.rmtree(SMOKE['base'], ignore_errors=True)
        SMOKE['base'] = None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('train', 'detect', 'test'))
    parser.add_argument('--systems', default=','.join(NETWORKS))
    parser.add_argument('--seeds', default='43,44')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--eval-workers', type=int, default=2)
    parser.add_argument('--wait', action='store_true', help='wait for the fold-1 selection of the main run')
    parser.add_argument('--smoke', action='store_true',
                        help='miniature run in a temporary directory (deleted): smoke budget, few test frames, all commands')
    args = parser.parse_args()
    if args.smoke:
        smoke(args.systems.split(',')[0], int(args.seeds.split(',')[0]), args.workers, args.eval_workers)
        return
    systems = [s for s in args.systems.split(',') if s]
    if any(s not in NETWORKS for s in systems):
        raise ValueError(f'systems must be among {NETWORKS}')
    seeds = [int(s) for s in args.seeds.split(',')]
    for system in systems:
        for seed in seeds:
            if args.command == 'train':
                train_one(system, seed, args.workers, args.eval_workers, args.wait)
            elif args.command == 'detect':
                detect_one(system, seed)
            else:
                print(json.dumps({k: test_one(system, seed)[k] for k in ('system', 'seed', 'f1', 'tp', 'fp', 'fn')}), flush=True)


if __name__ == '__main__':
    main()
