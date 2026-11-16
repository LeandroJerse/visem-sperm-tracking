"""Sensitivity diagnostics for grouped individuals (classes 0 and 2).

Agreed on 16/11/2026 as fixed secondary diagnostics: exclusive matching with
IoU >= 0.30 and with centre distance <= 10 px. The primary metric remains
IoU >= 0.50 in avaliacao_individuos; nothing here replaces or selects by it.
Clusters (class 1) are excluded on both sides, as in the primary grouping.
"""
import numpy as np
from scipy.optimize import linear_sum_assignment

CRITERIA = {
    'iou_030': dict(kind='iou', threshold=0.30),
    'centro_10px': dict(kind='centre', threshold=10.0),
}
INDIVIDUALS = (0, 2)


def _iou_matrix(truth: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    tx2, ty2 = truth[:, 0] + truth[:, 2], truth[:, 1] + truth[:, 3]
    px2, py2 = predicted[:, 0] + predicted[:, 2], predicted[:, 1] + predicted[:, 3]
    iw = np.clip(np.minimum(tx2[:, None], px2[None]) - np.maximum(truth[:, 0][:, None], predicted[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ty2[:, None], py2[None]) - np.maximum(truth[:, 1][:, None], predicted[:, 1][None]), 0, None)
    inter = iw * ih
    union = (truth[:, 2] * truth[:, 3])[:, None] + (predicted[:, 2] * predicted[:, 3])[None] - inter
    return inter / union


def _centre_distance(truth: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    tx, ty = truth[:, 0] + truth[:, 2] / 2, truth[:, 1] + truth[:, 3] / 2
    px, py = predicted[:, 0] + predicted[:, 2] / 2, predicted[:, 1] + predicted[:, 3] / 2
    return np.hypot(tx[:, None] - px[None], ty[:, None] - py[None])


def count_matches(truth: list, predicted: list, criterion: dict) -> int:
    """Exclusive matches: maximize cardinality, then quality (IoU or closeness).

    truth and predicted are lists of [x, y, width, height] for individuals.
    """
    if not truth or not predicted:
        return 0
    t = np.asarray(truth, dtype=float).reshape(-1, 4)
    p = np.asarray(predicted, dtype=float).reshape(-1, 4)
    if criterion['kind'] == 'iou':
        quality = _iou_matrix(t, p)
        valid = quality >= criterion['threshold']
    elif criterion['kind'] == 'centre':
        distance = _centre_distance(t, p)
        valid = distance <= criterion['threshold']
        quality = 1.0 - distance / (criterion['threshold'] + 1.0)
    else:
        raise ValueError('unknown criterion kind')
    bonus = min(len(t), len(p)) + 1
    rows, cols = linear_sum_assignment(np.where(valid, bonus + quality, 0.0), maximize=True)
    return int(valid[rows, cols].sum())


def _metrics(tp: int, fp: int, fn: int) -> dict:
    denominator = 2 * tp + fp + fn
    return dict(tp=tp, fp=fp, fn=fn,
                precisao=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None,
                f1=2 * tp / denominator if denominator else None)


def evaluate_sensitivity(rows: list, criteria: dict = CRITERIA) -> dict:
    """Aggregate counts before metrics, overall and by participant."""
    if not rows:
        raise ValueError('empty prediction set')
    counts = {name: {} for name in criteria}
    for row in rows:
        if len(row['boxes']) != len(row['labels']):
            raise ValueError('box/label length mismatch')
        truth = [a[1:] for a in row['annotations'] if int(a[0]) in INDIVIDUALS]
        predicted = [b for b, label in zip(row['boxes'], row['labels']) if int(label) in INDIVIDUALS]
        participant = str(row['participant'])
        for name, criterion in criteria.items():
            tp = count_matches(truth, predicted, criterion)
            bucket = counts[name].setdefault(participant, [0, 0, 0])
            bucket[0] += tp
            bucket[1] += len(predicted) - tp
            bucket[2] += len(truth) - tp
    result = {}
    for name, groups in counts.items():
        total = [sum(values[i] for values in groups.values()) for i in range(3)]
        result[name] = dict(criterion=criteria[name], aggregate=_metrics(*total),
                            by_participant={g: _metrics(*groups[g]) for g in sorted(groups)})
    return result
