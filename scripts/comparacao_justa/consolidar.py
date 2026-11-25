"""Pools the five test folds of every system (each participant tested once) into one synthesis JSON.

Counts are summed before metrics. Uncertainty: paired bootstrap over the 20
participants (2000 replicates, seed 42), descriptive only.
"""
import json
from datetime import datetime, timezone
from itertools import combinations

import numpy as np

from scripts.analise.avaliacao_rastreamento import combine_clear, combine_hota
from scripts.comparacao_justa import estagio2, plano
from scripts.comparacao_justa.rastreamento import OUTPUT as TRACKING

SYNTHESIS = plano.OUTPUT / 'sintese.json'
TRACKS = ('bruta', 'pipeline')


def f1(tp, fp, fn):
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else None


def load(system: str) -> list:
    return [estagio2.read_json(estagio2.TEST_DIR / system / f'fold{f["fold"]}' / 'resumo.json') for f in plano.load()['folds']]


def pool(folds: list, track: str) -> dict:
    tp = sum(f['tracks'][track]['tp'] for f in folds)
    fp = sum(f['tracks'][track]['fp'] for f in folds)
    fn = sum(f['tracks'][track]['fn'] for f in folds)
    participants = {p: v for f in folds for p, v in f['tracks'][track]['by_participant'].items()}
    coverage = {}
    for c in ('0', '2'):
        items = [f['tracks'][track]['aggregate']['cobertura_por_classe'][c] for f in folds]
        coverage[c] = dict(anotacoes=sum(i['anotacoes'] for i in items), localizadas=sum(i['localizadas'] for i in items))
    sensitivity = {}
    for criterion in folds[0]['tracks'][track]['sensitivity']:
        totals = [f['tracks'][track]['sensitivity'][criterion]['aggregate'] for f in folds]
        s_tp, s_fp, s_fn = (sum(t[n] for t in totals) for n in ('tp', 'fp', 'fn'))
        sensitivity[criterion] = dict(tp=s_tp, fp=s_fp, fn=s_fn, f1=f1(s_tp, s_fp, s_fn))
    per_f1 = [v['f1'] for v in participants.values() if v['f1'] is not None]
    return dict(tp=tp, fp=fp, fn=fn, f1=f1(tp, fp, fn), precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None, macro_f1=float(np.mean(per_f1)) if per_f1 else None,
                by_participant=participants, coverage=coverage, sensitivity=sensitivity,
                settings={f['fold']: f['tracks'][track]['setting'] for f in folds})


def bootstrap(results: dict, track: str, seed: int = 42, replicates: int = 2000) -> dict:
    systems = list(results)
    participants = sorted(results[systems[0]][track]['by_participant'], key=int)
    counts = {s: np.array([[results[s][track]['by_participant'][p][n] for n in ('tp', 'fp', 'fn')] for p in participants], float)
              for s in systems}
    draws = np.random.default_rng(seed).integers(0, len(participants), (replicates, len(participants)))

    def scores(system):
        sample = counts[system][draws].sum(axis=1)
        return 2 * sample[:, 0] / (2 * sample[:, 0] + sample[:, 1] + sample[:, 2])
    distributions = {s: scores(s) for s in systems}
    pairs = {}
    for a, b in combinations(systems, 2):
        difference = distributions[a] - distributions[b]
        per = [(results[a][track]['by_participant'][p]['f1'] or 0) - (results[b][track]['by_participant'][p]['f1'] or 0)
               for p in participants]
        pairs[f'{a}|{b}'] = dict(difference=results[a][track]['f1'] - results[b][track]['f1'],
                                 ci95=[float(np.quantile(difference, .025)), float(np.quantile(difference, .975))],
                                 wins_a=int(sum(d > 0 for d in per)), wins_b=int(sum(d < 0 for d in per)))
    intervals = {s: [float(np.quantile(d, .025)), float(np.quantile(d, .975))] for s, d in distributions.items()}
    return dict(participants=participants, replicates=replicates, seed=seed, f1_ci95=intervals, pairs=pairs)


def tracking(system: str) -> dict:
    folds = [estagio2.read_json(TRACKING / system / f'fold{f["fold"]}.json') for f in plano.load()['folds']]
    result = {}
    for criterion in ('iou', 'centro_10px'):
        videos = [v[criterion] for f in folds for v in f['test_by_participant'].values()]
        combined = combine_hota([{k: np.asarray(x) for k, x in v['hota_parts'].items()} for v in videos])
        combined.pop('parts')
        result[criterion] = dict(hota={k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in combined.items()},
                                 clear=combine_clear([v['clear'] for v in videos]))
    result['winners'] = {f['fold']: f['winner'] for f in folds}
    return result


def main():
    plan = plano.load()
    results = {s: {t: pool(load(s), t) for t in TRACKS} for s in plan['systems']}
    synthesis = dict(plan_sha256=plan['sha256'], created_at=datetime.now(timezone.utc).isoformat(),
                     results=results, bootstrap={t: bootstrap(results, t) for t in TRACKS})
    synthesis['tracking'] = {}
    for system in plan['systems']:
        try:
            synthesis['tracking'][system] = tracking(system)
        except FileNotFoundError:
            synthesis['tracking'][system] = None
    SYNTHESIS.write_text(json.dumps(synthesis, indent=2, ensure_ascii=False, default=float), encoding='utf-8')
    for track in TRACKS:
        print(track)
        for system, value in sorted(results.items(), key=lambda kv: -kv[1][track]['f1']):
            print(f"  {system:20s} F1 {value[track]['f1']:.4f} macro {value[track]['macro_f1']:.4f} "
                  f"P {value[track]['precision']:.3f} R {value[track]['recall']:.3f} "
                  f"pequenos {value[track]['coverage']['2']['localizadas']}/{value[track]['coverage']['2']['anotacoes']}")


if __name__ == '__main__':
    main()
