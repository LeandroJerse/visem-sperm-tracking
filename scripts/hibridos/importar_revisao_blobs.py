"""Validate human decisions against the issued cards before attaching reviews."""
from copy import deepcopy
import numpy as np
from scripts.hibridos import treino_blobs_recuperacao as training


def validate_review(original, submitted):
    expected = {r['id']: r for r in original['records']}
    rows = submitted['records']
    if len(rows) != len(expected) or {r['id'] for r in rows} != set(expected):
        raise ValueError('missing, duplicate or unexpected review IDs')
    if not isinstance(submitted.get('reviewer'), str) or not submitted['reviewer'].strip():
        raise ValueError('reviewer required')
    for row in rows:
        base = expected[row['id']]
        if {k:v for k,v in row.items() if k != 'decision'} != {k:v for k,v in base.items() if k != 'decision'}:
            raise ValueError('review identity or provenance changed')
        if row['decision'] not in {'negative','possible_individual','uncertain','pending'}:
            raise ValueError('unknown decision')
    return deepcopy(submitted)


def attach_review(record, image, annotations, submitted):
    if record['split'] != 'train':
        raise ValueError('human mining restricted to training')
    rows = [r for r in submitted['records'] if str(r['participant']) == str(record['group']) and r['frame'] == record['frame']]
    for row in rows:
        if row['image_sha256'] != training.array_hash(image, np.uint8) or row['annotation_sha256'] != training.array_hash(annotations, np.float64):
            raise ValueError('decoded source does not match review')
    approved = [r['box'] for r in rows if r['decision'] == 'negative']
    available = {tuple(b) for b in record['boxes']}
    if any(tuple(b) not in available for b in approved):
        raise ValueError('reviewed proposal missing')
    review = training.review_manifest(image, annotations, approved, submitted['reviewer'])
    record['review'] = review
    record['reviewed_negative_mask'] = training.reviewed_mask(image, annotations, record['boxes'], review) & (record['labels'] == -1)
    if int(record['reviewed_negative_mask'].sum()) != len(approved):
        raise ValueError('reviewed negative conflicts with conservative labels or annotations')
    return record
