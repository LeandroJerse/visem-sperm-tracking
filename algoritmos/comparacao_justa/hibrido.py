"""Hybrid pipelines (classic proposals + SVM acceptance of individuals) trainable on any participant set.

Same proposals, features, label assignment, negative sampling and decision rule as
`algoritmos.hibridos.individuos_temporal`, without its fixed list of training
participants (the fold decides the participants). Single target: individuals
0+2 versus annotation-distant background; clusters (class 1) and ambiguous
proposals are not positives. Training-only normalization (StandardScaler inside
the pipeline). No subtype classifier: outputs are individuals (label 0).
"""
import numpy as np

from algoritmos.hibridos.features import assign, describe
from algoritmos.hibridos.individuos_temporal import predict_record, proposals
from algoritmos.hibridos.learning import estimator

DIMENSIONS = {'compact': 20, 'hog': 308}


def make_record(image: np.ndarray, proposal: dict, annotations=None) -> dict:
    """Proposals and features of one frame; labels only when annotations are given (training)."""
    boxes = np.asarray(proposals(image, proposal['config'], proposal['loader']), float).reshape(-1, 4)
    record = dict(boxes=boxes, features=describe(image, boxes).astype(np.float32))
    if annotations is not None:
        rows = np.asarray(annotations, float).reshape(-1, 5)
        record['labels'] = assign(boxes, rows) if len(boxes) else np.empty(0, int)
    return record


def fit(records: list, options: dict) -> dict:
    """records: dicts with features, labels, group (participant id) and frame."""
    dimensions = DIMENSIONS[options['features']]
    xs, ys = [], []
    counts = dict(positive0=0, positive2=0, cluster_negative=0, background=0, ignored=0, frames=len(records))
    for record in records:
        labels = np.asarray(record['labels'])
        features = np.asarray(record['features'], float)[:, :dimensions]
        if features.shape != (len(labels), dimensions) or not np.isfinite(features).all():
            raise ValueError('invalid training features')
        annotated = np.flatnonzero(np.isin(labels, [0, 1, 2]))
        background = np.flatnonzero(labels == 3)
        positive = np.isin(labels, [0, 2])
        rng = np.random.default_rng(42 + int(record['group']) * 10000 + int(record['frame']))
        background = rng.choice(background, min(len(background), max(20, 3 * int(positive.sum()))), replace=False)
        selected = np.r_[annotated, background].astype(int)
        xs.append(features[selected])
        ys.append(positive[selected].astype(int))
        counts['positive0'] += int(np.sum(labels == 0))
        counts['positive2'] += int(np.sum(labels == 2))
        counts['cluster_negative'] += int(np.sum(labels == 1))
        counts['background'] += int(len(background))
        counts['ignored'] += int(np.sum(labels == -1))
    x, y = np.concatenate(xs), np.concatenate(ys)
    if set(y.tolist()) != {0, 1}:
        raise ValueError('both individuals and negatives required')
    acceptance = estimator(options).fit(x, y)
    return dict(schema='comparacao_justa_hybrid_v1', acceptance=acceptance, classification=None,
                dimensions=dimensions, options=dict(options), threshold=0.0, nms=float(options.get('nms', 0.5)),
                groups=sorted({str(r['group']) for r in records}, key=int), counts=counts)


def scores(record: dict, model: dict) -> np.ndarray:
    features = record['features'][:, :model['dimensions']]
    if not len(features):
        return np.empty(0)
    return model['acceptance'].decision_function(features)


def finalize(record: dict, model: dict, margin: np.ndarray, threshold: float):
    """Threshold on the SVM margin, then per-group NMS (same order as the frozen hybrids)."""
    if not len(record['boxes']):
        return np.empty((0, 4)), np.empty(0)
    boxes, _labels, kept = predict_record(dict(boxes=record['boxes'], features=record['features']), model,
                                          threshold=threshold, scores=margin)
    return np.asarray(boxes, float).reshape(-1, 4), np.asarray(kept, float)
