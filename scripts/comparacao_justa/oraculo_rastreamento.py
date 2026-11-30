"""Tracking oracle of the fair comparison: annotated boxes fed to the same tracker, per fold.

The ceiling of the association step on the same 20 test videos as the nine detectors. Per fold:
the annotated individual boxes (classes 0 and 2, score 1.0) play the detections; conditions
t01..t05 (no scores, so no t06) run on the internal-validation videos; the highest combined HOTA
(IoU similarity) wins, ties keep the lowest id; the winner runs once on the test videos.
Same tracker, conditions, segments and metrics as rastreamento.py. Output:
resultados/comparacao_justa/round0/rastreamento/oraculo/fold<n>.json (same format).

  .venv/Scripts/python.exe -m scripts.comparacao_justa.oraculo_rastreamento
"""
import json
from datetime import datetime, timezone

from algoritmos.rastreamento.rastreador import validate_config
from scripts.comparacao_justa import dados, plano
from scripts.comparacao_justa.rastreamento import CONDITIONS, OUTPUT, _plain, combine, ground_truth, track_video

SYSTEM = 'oraculo'


def oracle_detections(truth: list) -> list:
    return [([box for _, box in frame], [1.0] * len(frame)) for frame in truth]


def run_fold(fold_number: int) -> str:
    target = OUTPUT / SYSTEM / f'fold{fold_number}.json'
    if target.is_file():
        return 'cached'
    plan = plano.load()
    fold = plan['folds'][fold_number]
    conditions = {n: validate_config(dict(c)) for n, c in CONDITIONS.items() if n != 't06'}

    def video(participant, config):
        truth = ground_truth(participant)
        return track_video(oracle_detections(truth), truth, config, sorted(dados.annotated_frames(participant)))

    selection = {n: combine([video(p, c) for p in fold['validation']]) for n, c in conditions.items()}
    scores = {n: m['iou']['hota']['hota'] for n, m in selection.items()}
    winner = min(scores, key=lambda n: (-scores[n], n))
    per_video = {p: video(p, conditions[winner]) for p in fold['test']}
    test = combine(list(per_video.values()))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(dict(
        system=SYSTEM, fold=fold_number, plan_sha256=plan['sha256'], t06_high_score=None,
        conditions={n: dict(c) for n, c in conditions.items()},
        validation={n: {c: dict(hota=m[c]['hota'], clear=m[c]['clear']) for c in m} for n, m in selection.items()},
        winner=winner, test=test,
        test_by_participant={p: {c: dict(clear=v[c]['clear'], hota=combine([v])[c]['hota'], hota_parts=v[c]['hota_parts'],
                                         segments=v[c]['segments']) for c in v} for p, v in per_video.items()},
        created_at=datetime.now(timezone.utc).isoformat()), indent=2, default=_plain), encoding='utf-8')
    return f"{winner} HOTA={test['iou']['hota']['hota']:.4f}"


def main():
    from concurrent.futures import ProcessPoolExecutor
    folds = [f['fold'] for f in plano.load()['folds']]
    with ProcessPoolExecutor(len(folds)) as pool:
        for fold, status in zip(folds, pool.map(run_fold, folds)):
            print('oraculo fold', fold, status, flush=True)


if __name__ == '__main__':
    main()
