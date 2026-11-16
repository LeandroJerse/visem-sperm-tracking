"""Blobs-only recovery component; frozen scale-space models remain unchanged."""
import numpy as np
from . import blobs_escalas as baseline, comum
from .features import describe
from .learning import predict_record as legacy_predict

SCHEMA = 'recovery_v1'


def validate(config):
    comum.validate_family(config, 'blobs')
    if config.get('schema') != SCHEMA:
        raise ValueError('unsupported proposal schema')
    if not np.isfinite(config['recovery_threshold']):
        raise ValueError('nonfinite recovery threshold')
    for branch in (config['base'], config['recovery']):
        if branch is None:
            continue
        baseline.validate(branch)
        repeat = branch.get('repeatability', 2)
        if type(repeat) is not int or repeat < 1:
            raise ValueError('repeatability must be a positive integer')
    if config['base'] is None:
        raise ValueError('base branch is required')


def propose(image, config):
    validate(config)
    base, base_detail = baseline.propose(image, config['base'])
    branches = [base_detail]
    boxes = list(base)
    origin = [0] * len(base)
    seen = {tuple(box) for box in base}
    duplicates = 0
    if config['recovery'] is not None:
        extra, detail = baseline.propose(image, config['recovery'])
        branches.append(detail)
        for box in extra:
            key = tuple(box)
            if key in seen:
                duplicates += 1
                continue
            seen.add(key); boxes.append(box); origin.append(1)
    output = np.asarray(boxes, float).reshape(-1, 4)
    unlimited = np.concatenate([b['unlimited_boxes'] for b in branches])
    return output, {'origin': np.asarray(origin, int), 'branches': branches,
                    'unlimited_boxes': unlimited, 'generated': sum(b['generated'] for b in branches),
                    'capped': sum(b['capped'] for b in branches), 'duplicates': duplicates}


def generate_candidates(image, config):
    return propose(image, config)[0]


def predict_record(record, model, threshold=None):
    """Branch-specific acceptance, followed by joint group-wise NMS."""
    validate(model['config'])
    cut = model['threshold'] if threshold is None else threshold
    if not np.isfinite(cut):
        raise ValueError('nonfinite base threshold')
    features = record['features'][:, :model['dimensions']]
    origin = np.asarray(record['origin'])
    if len(origin) != len(features) or not np.isin(origin, [0, 1]).all():
        raise ValueError('invalid branch provenance')
    if not len(features):
        return np.empty((0, 4)), np.empty(0, int), np.empty(0)
    scores = model['acceptance'].decision_function(features)
    cuts = np.where(origin == 0, cut, model['config']['recovery_threshold'])
    keep = scores >= cuts
    filtered = {'boxes': record['boxes'][keep], 'features': record['features'][keep]}
    return legacy_predict(filtered, model, rejection=False)


def train(records, options, config, threshold):
    validate(config)
    return comum.train(records, options, config, threshold, 'blobs')


def load_model(directory):
    model = comum.load_model(directory, 'blobs')
    validate(model['config'])
    return model


def predict(image, model):
    boxes, detail = propose(image, model['config'])
    return predict_record({'boxes': boxes, 'features': describe(image, boxes),
                           'origin': detail['origin']}, model)
