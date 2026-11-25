"""Evaluation helpers shared by all stages; wraps the approved individuals evaluator unchanged."""
from functools import lru_cache

from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.comparacao_justa import dados


@lru_cache(maxsize=200000)
def _annotations(participant: str, frame: int) -> tuple:
    return tuple(tuple(row) for row in dados.annotations(participant, frame))


def annotations_for(ids: list) -> dict:
    result = {}
    for key in ids:
        participant, frame = key.split(':')
        result[key] = [list(row) for row in _annotations(participant, int(frame))]
    return result


def row(participant: str, frame: int, boxes, labels, scores=None, semantics='individual_only') -> dict:
    return dict(id=f'{participant}:{frame}', participant=str(participant), frame_index=int(frame),
                boxes=[[float(v) for v in box] for box in boxes], labels=[int(v) for v in labels],
                scores=None if scores is None else [float(v) for v in scores], label_semantics=semantics)


def summarize(rows: list) -> dict:
    """Individuals F1 with summed counts, plus per-participant counts."""
    result = evaluate_predictions(rows, annotations_for([r['id'] for r in rows]))
    group = result['aggregate']['por_grupo']['individuos']
    participants = {p: {k: v['por_grupo']['individuos'][k] for k in ('tp', 'fp', 'fn', 'precisao', 'recall', 'f1')}
                    for p, v in result['by_participant'].items()}
    return dict(f1=group['f1'] if group['f1'] is not None else 0.0, tp=group['tp'], fp=group['fp'], fn=group['fn'],
                precision=group.get('precisao'), recall=group.get('recall'), by_participant=participants)


def best_threshold(trials: list) -> dict:
    """trials: [{threshold, f1, ...}]; max F1, tie -> higher threshold."""
    return max(trials, key=lambda t: (t['f1'], t['threshold'] if t['threshold'] is not None else 0.0))
