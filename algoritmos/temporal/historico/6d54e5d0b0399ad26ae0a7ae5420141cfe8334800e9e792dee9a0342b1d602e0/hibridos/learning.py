"""Grouped, two-stage SVM with training-only sampling and explicit scores."""
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC, SVC
from sklearn.dummy import DummyClassifier
from .features import COMPACT_SIZE
from .proposals import suppress

FOLDS = (('11','23','36'), ('15','19','21','22','35','60'))


def group_folds(records):
    groups = {r['group'] for r in records}
    if groups != set(FOLDS[0]+FOLDS[1]):
        raise ValueError('training participants must match frozen folds')
    for validation in FOLDS:
        yield sorted(groups-set(validation)), list(validation)


def estimator(options):
    if options['kernel'] == 'linear':
        classifier = LinearSVC(C=options['C'], class_weight='balanced', dual='auto', max_iter=20000, random_state=42)
    else:
        classifier = SVC(C=options['C'], gamma=options.get('gamma','scale'), class_weight='balanced', cache_size=300)
    return make_pipeline(StandardScaler(), classifier)


def fit_model(records, options):
    dimensions = COMPACT_SIZE if options.get('features') == 'compact' else 308
    xs, ys = [], []
    for record in records:
        labels = record['labels']; positive = np.flatnonzero((labels >= 0) & (labels < 3))
        negative = np.flatnonzero(labels == 3)
        rng = np.random.default_rng(42+int(record['group'])*10000+record['frame'])
        if len(negative):
            negative = rng.choice(negative, min(len(negative), max(20,len(positive)*3)), replace=False)
        indices = np.r_[positive, negative]
        xs.append(record['features'][indices, :dimensions]); ys.append(labels[indices])
        if 'extra_negatives' in record:
            xs.append(record['extra_negatives'][:, :dimensions]); ys.append(np.full(len(record['extra_negatives']),3))
    x = np.concatenate(xs); y = np.concatenate(ys)
    if not len(x) or not np.any(y < 3) or not np.any(y == 3):
        raise ValueError('need audited positives and negatives')
    acceptance = estimator(options).fit(x, (y < 3).astype(int))
    positive = y < 3
    if len(np.unique(y[positive])) == 1:
        classification = DummyClassifier(strategy='most_frequent').fit(x[positive], y[positive])
    else:
        classification = estimator(options).fit(x[positive], y[positive])
    return {'acceptance': acceptance, 'classification': classification, 'dimensions': dimensions,
            'options': options, 'groups': sorted({r['group'] for r in records}),
            'counts': {str(c): int(np.sum(y == c)) for c in (0,1,2,3)},
            'missing_classes': sorted({0,1,2}-set(y[positive].tolist())),
            'negative_policy': 'homogeneous annotation-distant regions; ambiguous structures excluded'}


def predict_record(record, model, threshold=0., rejection=True, nms=.5):
    features = record['features'][:, :model['dimensions']]
    if not len(features):
        return np.empty((0,4)), np.empty(0,int), np.empty(0)
    scores = model['acceptance'].decision_function(features)
    indices = np.flatnonzero(scores >= threshold) if rejection else np.arange(len(scores))
    labels = model['classification'].predict(features[indices]) if len(indices) else np.empty(0,int)
    # Suppression is within output group; preserve the historical group contract.
    selected = []
    for group in ((0,2),(1,)):
        subset = np.flatnonzero(np.isin(labels, group))
        selected.extend(subset[suppress(record['boxes'][indices[subset]],scores[indices[subset]],nms)].tolist())
    selected = np.asarray(sorted(selected),int)
    return record['boxes'][indices[selected]], labels[selected], scores[indices[selected]]
