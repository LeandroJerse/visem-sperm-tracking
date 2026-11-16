"""Explicit participant folds for comparable hybrid experiments.

Historical training and extraction modules remain unchanged so their caches
can still be verified. This module never selects folds by model performance.
"""
import numpy as np
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from algoritmos.classicos.limiarizacao_hibrida import FEATURE_NAMES
from algoritmos.classicos.svm_limiarizacao import SVMModel


def fixed_splits(labels, groups, partitions):
    labels, groups = np.asarray(labels), np.asarray(groups)
    if labels.ndim != 1 or groups.shape != labels.shape or not len(labels):
        raise ValueError('labels and groups must be nonempty matching vectors')
    if not np.isin(labels, [0, 1, 2]).all():
        raise ValueError('invalid classes')
    if not isinstance(partitions, (list, tuple)) or len(partitions) < 2:
        raise ValueError('at least two explicit partitions required')
    flat = [g for part in partitions for g in part]
    if (any(not isinstance(part, (list, tuple)) or not part for part in partitions)
            or any(not isinstance(g, str) or not g.strip() for g in flat)
            or len(set(flat)) != len(flat) or set(flat) != set(groups.tolist())):
        raise ValueError('partitions must cover each observed participant exactly once')
    result = []
    for part in partitions:
        valid = np.isin(groups, part)
        train, validation = np.flatnonzero(~valid), np.flatnonzero(valid)
        if set(labels[train]) != {0, 1, 2} or set(labels[validation]) != {0, 1, 2}:
            raise ValueError('each fixed fold must contain all three classes on both sides')
        result.append((train, validation))
    return result


def train_fixed_model(features, labels, groups, fingerprint, partitions):
    x, y, groups = np.asarray(features), np.asarray(labels), np.asarray(groups)
    if x.shape != (len(y), len(FEATURE_NAMES)) or not np.isfinite(x).all():
        raise ValueError('invalid feature matrix')
    splits = fixed_splits(y, groups, partitions)
    pipeline = Pipeline([('scale', StandardScaler()),
                         ('svm', SVC(kernel='rbf', class_weight='balanced', probability=False))])
    search = GridSearchCV(pipeline, {'svm__C': [1.0], 'svm__gamma': [.1]},
                          scoring='f1_macro', cv=splits, n_jobs=1, error_score='raise', refit=True)
    search.fit(x, y)
    folds = [{'train_groups': sorted(set(groups[tr])), 'validation_groups': sorted(set(groups[va])),
              'train_counts': {str(k): int((y[tr] == k).sum()) for k in range(3)},
              'validation_counts': {str(k): int((y[va] == k).sum()) for k in range(3)}} for tr, va in splits]
    report = {'samples': len(y), 'counts': {str(k): int((y == k).sum()) for k in range(3)},
              'folds': folds, 'seed': 42, 'seed_note': 'Recorded for continuity; explicit folds do not use RNG.',
              'fold_protocol': 'explicit_participants_v1', 'best_parameters': search.best_params_,
              'best_cv_macro_f1': float(search.best_score_),
              'trials': [{'parameters': search.best_params_, 'mean_macro_f1': float(search.best_score_),
                          'std_macro_f1': float(search.cv_results_['std_test_score'][0])}],
              'scope': 'One fixed parameter combination; matched-proposal CV, not independent final performance.'}
    return SVMModel(search.best_estimator_, fingerprint, tuple(sorted(set(groups)))), report
