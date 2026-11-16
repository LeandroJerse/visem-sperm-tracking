"""Paired candidate comparisons and nested participant LOGO; no dataset I/O."""
import json
import numpy as np
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.treinamento import evaluated_row, summarize
from scripts.hibridos import treino_blobs_recuperacao as training

OBJECTIVES = ('f1', 'recall', 'small_recall')


def decide(rows, control):
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('duplicate candidate id')
    reference = next((r for r in rows if r['id'] == control), None)
    if reference is None:
        raise ValueError('missing control')
    # Undefined small recall means no small examples: omit that objective for all.
    active = [k for k in OBJECTIVES if all(r[k] is not None for r in rows)]
    if 'f1' not in active or 'recall' not in active:
        raise ValueError('undefined primary metrics cannot select a configuration')
    if any(r['small_recall'] is None for r in rows) and not all(r['small_recall'] is None for r in rows):
        raise ValueError('inconsistent small denominators')
    if any(not np.isfinite(r[k]) or not 0 <= r[k] <= 1 for r in rows for k in active):
        raise ValueError('invalid metric')
    def dominates(a, b):
        return all(a[k] >= b[k] for k in active) and any(a[k] > b[k] for k in active)
    frontier = [r['id'] for r in rows if not any(dominates(other, r) for other in rows)]
    eligible = [r for r in rows if r['f1'] > reference['f1'] and
                all(r[k] >= reference[k] for k in active if k != 'f1')]
    best_f1 = max((r['f1'] for r in eligible), default=reference['f1'])
    tied_best = [r['id'] for r in eligible if r['f1'] == best_f1]
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in active), []).append(r['id'])
    return {'selected': tied_best[0] if len(tied_best) == 1 else control,
            'frontier': frontier, 'eligible': [r['id'] for r in eligible],
            'ties': [v for v in groups.values() if len(v) > 1],
            'ambiguous_best': tied_best if len(tied_best) > 1 else [],
            'omitted_objectives': [k for k in OBJECTIVES if k not in active],
            'rule': 'strict F1 gain without total/small recall loss; retain control on unresolved ties'}


def metric_row(identifier, summary):
    m = summary['aggregate']['por_grupo']['individuos']
    return {'id': identifier, **m, 'small_recall': summary['aggregate']['cobertura_por_classe']['2']['recall']}


def validate(records_by_id, conditions, control):
    ids = [c['id'] for c in conditions]
    if len(set(ids)) != len(ids) or set(ids) != set(records_by_id) or control not in ids:
        raise ValueError('invalid candidate identity')
    expected = None
    groups = None
    for item in conditions:
        algorithm.validate(item['config'])
        records = records_by_id[item['id']]
        if not records or any(r['split'] != 'train' for r in records):
            raise ValueError('selection accepts training participants only')
        keys = [(r['group'], r['video_id'], r['frame']) for r in records]
        if len(set(keys)) != len(keys):
            raise ValueError('duplicate sample')
        manifest = {key: np.asarray(r['annotations']).tolist() for key, r in zip(keys, records)}
        if expected is not None and manifest != expected:
            raise ValueError('candidates must share exact samples and annotations')
        expected = manifest
        groups = sorted({r['group'] for r in records})
    if len(groups) < 3:
        raise ValueError('nested participant CV needs at least three groups')
    return groups


def evaluate(records, model, threshold):
    rows = []
    for record in records:
        boxes, labels, _ = algorithm.predict_record(record, model, threshold)
        rows.append(evaluated_row(record, boxes, labels))
    return rows


def nested(records_by_id, conditions, control, max_fits):
    """Return out-of-outer-fold predictions plus an independent full-train choice.

    The entire finite grid must be fixed before this call. Returns no promoted
    model. Historical exposure is not undone by the nested procedure.
    """
    groups = validate(records_by_id, conditions, control)
    n = len(groups)
    # Unique training subsets: omit two groups inside, one outside/final LOGO.
    required = sum((n*(n-1)//2 + n) * (1+c['mining']['rounds']) for c in conditions)
    if type(max_fits) is not int or max_fits < required:
        raise ValueError(f'fit budget {max_fits} is below preflight upper bound {required}')
    condition_map = {c['id']: c for c in conditions}
    fits = 0
    cache = {}  # Call-local: never reuse models across datasets or source versions.

    def train_and_score(item, train_groups, valid_groups):
        nonlocal fits
        if set(train_groups) & set(valid_groups):
            raise ValueError('participant leakage')
        records = records_by_id[item['id']]
        train = [r for r in records if r['group'] in train_groups]
        valid = [r for r in records if r['group'] in valid_groups]
        key = (item['id'], tuple(sorted(train_groups)))
        if key not in cache:
            model, mining = training.fit(train, item['options'], item['config'], item['threshold'], item['mining'])
            fits += 1 + mining['rounds']
            cache[key] = model, mining
        else:
            model, mining = cache[key]
        return evaluate(valid, model, item['threshold']), mining

    def internal_search(available):
        trials = []
        for item in conditions:
            rows = []; traces = []
            for held in available:
                found, mined = train_and_score(item, [g for g in available if g != held], [held])
                rows.extend(found); traces.append({'held_out': held, 'mining': mined})
            summary = summarize(rows)
            trials.append({'id': item['id'], 'summary': summary, 'folds': traces})
        decision = decide([metric_row(t['id'], t['summary']) for t in trials], control)
        return decision, trials

    outer = []; folds = []
    for held in groups:
        available = [g for g in groups if g != held]
        decision, trials = internal_search(available)
        rows, mined = train_and_score(condition_map[decision['selected']], available, [held])
        outer.extend(rows)
        folds.append({'held_out': held, 'train': available, 'inner_groups': available,
                      'decision': decision, 'inner_trials': trials, 'mining': mined})
    final_decision, final_trials = internal_search(groups)
    assert fits <= required
    return {'outer': summarize(outer), 'outer_predictions': outer, 'folds': folds,
            'final_decision': final_decision, 'final_trials': final_trials,
            'fit_budget_upper_bound': required, 'fits_executed': fits,
            'conditions': json.loads(json.dumps(conditions)),
            'note': 'outer metrics evaluate selection procedure, not the final all-training configuration'}
