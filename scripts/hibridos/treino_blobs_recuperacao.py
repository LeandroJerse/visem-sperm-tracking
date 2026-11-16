"""Audited record preparation and fold-local hard-negative mining for blobs."""
from copy import deepcopy
import hashlib
import numpy as np
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.features import assign
from algoritmos.hibridos.treinamento import training_record


def array_hash(value, dtype):
    array = np.ascontiguousarray(value, dtype=dtype)
    return hashlib.sha256(str(array.shape).encode() + array.tobytes()).hexdigest()


def review_manifest(image, annotations, boxes, reviewer):
    """Package explicit human decisions; this function does not review examples."""
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError('identified reviewer required')
    return {'image_sha256': array_hash(image, np.uint8),
            'annotation_sha256': array_hash(np.asarray(annotations).reshape(-1, 5), np.float64),
            'negative_boxes': np.asarray(boxes, float).reshape(-1, 4).tolist(),
            'reviewer': reviewer, 'decision': 'reviewed_negative'}


def reviewed_mask(image, annotations, boxes, review):
    boxes = np.asarray(boxes, float).reshape(-1, 4)
    mask = np.zeros(len(boxes), bool)
    if review is None:
        return mask
    expected = review_manifest(image, annotations, review['negative_boxes'], review['reviewer'])
    if review != expected:
        raise ValueError('review provenance mismatch')
    reviewed = {tuple(b) for b in expected['negative_boxes']}
    safe = assign(boxes, annotations) == 3
    # Human decisions cannot override geometry that conflicts with an annotation.
    return safe & np.array([tuple(b) in reviewed for b in boxes], bool)


def prepare(image, annotations, sample, config, review=None):
    if sample['split'] != 'train':
        raise ValueError('only train records can be prepared for mining')
    boxes, detail = algorithm.propose(image, config)
    record = training_record(image, boxes, annotations, sample)
    record['origin'] = detail['origin']
    # Conservative negatives already in the initial fit are not mined twice.
    record['reviewed_negative_mask'] = reviewed_mask(image, annotations, boxes, review) & (record['labels'] == -1)
    record['review'] = deepcopy(review)
    record['image_sha256'] = array_hash(image, np.uint8)
    record['detail'] = detail
    return record


def fit(records, options, config, threshold, mining):
    if not records or any(r['split'] != 'train' for r in records):
        raise ValueError('mining accepts nonempty training records only')
    if mining['rounds'] not in (0, 1) or type(mining['rounds']) is not int:
        raise ValueError('bounded mining supports zero or one round')
    if type(mining['per_frame']) is not int or mining['per_frame'] < 1 or not np.isfinite(mining['score_min']):
        raise ValueError('invalid mining budget or margin')
    groups = sorted({r['group'] for r in records})
    if mining['rounds']:
        for record in records:
            mask = np.asarray(record['reviewed_negative_mask'], bool)
            if len(mask) != len(record['boxes']):
                raise ValueError('invalid reviewed mask')
            if not mask.any():
                continue
            review = record.get('review')
            if not review or not str(review.get('reviewer', '')).strip() or review.get('decision') != 'reviewed_negative':
                raise ValueError('explicit review required before mining')
            if review['image_sha256'] != record.get('image_sha256') or review['annotation_sha256'] != array_hash(record['annotations'], np.float64):
                raise ValueError('review does not match the training record')
            approved = {tuple(b) for b in review['negative_boxes']}
            if any(tuple(box) not in approved for box in record['boxes'][mask]):
                raise ValueError('reviewed mask includes unreviewed boxes')
    model = algorithm.train(records, options, config, threshold)
    trace = {'groups': groups, 'mined': 0, 'frames': [], 'rounds': 0,
             'initial_counts': model['counts'], 'missing_classes': model['missing_classes'],
             'policy': 'explicitly reviewed annotation-distant negatives from training participants only'}
    if not mining['rounds']:
        return model, trace
    updated = []
    for record in records:
        copy = dict(record)
        mask = np.asarray(record['reviewed_negative_mask'], bool)
        if len(mask) != len(record['boxes']):
            raise ValueError('invalid reviewed mask')
        safe = assign(record['boxes'], record['annotations']) == 3
        candidates = np.flatnonzero(mask & safe & (record['labels'] == -1))
        indices = np.empty(0, int)
        if len(candidates):
            margins = model['acceptance'].decision_function(record['features'][candidates, :model['dimensions']])
            order = np.argsort(-margins, kind='stable')
            indices = candidates[order[margins[order] >= mining['score_min']][:mining['per_frame']]]
        prior = record.get('extra_negatives', np.empty((0, record['features'].shape[1])))
        copy['extra_negatives'] = np.concatenate([prior, record['features'][indices]])
        updated.append(copy)
        trace['mined'] += len(indices)
        trace['frames'].append({'group': record['group'], 'frame': record['frame'], 'indices': indices.tolist()})
    if trace['mined']:
        model = algorithm.train(updated, options, config, threshold)
        trace['rounds'] = 1
    model['mining'] = trace
    return model, trace
