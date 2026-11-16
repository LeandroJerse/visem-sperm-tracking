"""Group-isolated SVM training and explicit artifact provenance.

Only unambiguous geometric pairs supply labels. Unmatched objects are not
assumed to be background. Persistence uses joblib: load only trusted artifacts.
"""

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.analise.avaliacao_deteccao import Objeto, iou
from .limiarizacao_hibrida import FEATURE_NAMES, FEATURE_VERSION, Inspection


def label_candidates(inspection: Inspection, annotations: list[Objeto]) -> list[dict]:
    """Unique bidirectional IoU >= .5 pairs, independent of predicted classes.

Multiple feasible partners on either side are ambiguous and excluded rather
than resolved by an arbitrary tie break. This is a training-label rule only;
historical evaluation keeps its original optimal matching unchanged.
"""
    if len({a.indice for a in annotations}) != len(annotations):
        raise ValueError('duplicate annotation indices')
    candidates = inspection.accepted
    overlaps = np.zeros((len(candidates), len(annotations)))
    for i, candidate in enumerate(candidates):
        box = candidate.detection.caixa
        obj = Objeto(i, 0, box.x, box.y, box.largura, box.altura)
        for j, annotation in enumerate(annotations):
            overlaps[i, j] = iou(obj, annotation)
    valid = overlaps >= .5
    rows = []
    for i, candidate in enumerate(candidates):
        partners = np.flatnonzero(valid[i])
        matched = len(partners) == 1 and int(valid[:, partners[0]].sum()) == 1
        j = int(partners[0]) if matched else None
        rows.append({'candidate_index': i, 'component_id': candidate.component_id,
                     'status': 'matched' if matched else 'ambiguous' if len(partners) else 'unmatched',
                     'label': int(annotations[j].classe) if matched else None,
                     'annotation_index': int(annotations[j].indice) if matched else None,
                     'iou': float(overlaps[i, j]) if matched else None})
    return rows


@dataclass
class SVMModel:
    pipeline: object
    fingerprint: str
    train_groups: tuple[str, ...]

    def predict(self, features: np.ndarray, fingerprint: str) -> np.ndarray:
        if fingerprint != self.fingerprint:
            raise ValueError('model and segmentation/feature configuration differ')
        features = np.asarray(features, dtype=float)
        if features.ndim != 2 or features.shape[1] != len(FEATURE_NAMES) or not np.isfinite(features).all():
            raise ValueError('invalid feature matrix')
        if not len(features):
            return np.empty(0, dtype=int)
        return self.pipeline.predict(features)


def train_model(features, labels, groups, fingerprint, c_values, gamma_values, folds, seed):
    """Tune on grouped CV, then refit on training data only. No external holdout.

CV scores are conditional classification scores on matched proposals, not
end-to-end detection scores or unbiased final-test estimates.
"""
    from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    x = np.asarray(features, dtype=float)
    y = np.asarray(labels)
    groups = np.asarray(groups)
    if x.ndim != 2 or x.shape[1] != len(FEATURE_NAMES) or not np.isfinite(x).all():
        raise ValueError('invalid training features')
    if y.ndim != 1 or groups.ndim != 1 or len(x) != len(y) or len(y) != len(groups):
        raise ValueError('training arrays must have matching lengths')
    if set(y.tolist()) != {0, 1, 2}:
        raise ValueError('training requires all three classes: 0, 1, 2')
    if not all(isinstance(g, str) and g.strip() for g in groups):
        raise ValueError('groups must be nonempty strings')
    if type(folds) is not int or folds < 2 or len(set(groups)) < folds:
        raise ValueError('insufficient independent groups for requested folds')
    if type(seed) is not int or seed < 0:
        raise ValueError('seed must be a nonnegative integer')
    for values in (c_values, gamma_values):
        if not isinstance(values, (list, tuple)) or not values:
            raise ValueError('explicit nonempty C and gamma grids are required')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in values):
            raise ValueError('C and gamma must be finite and positive')
    cv = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
    splits = list(cv.split(x, y, groups))
    fold_reports = []
    for train, validation in splits:
        if set(y[train]) != {0, 1, 2} or set(y[validation]) != {0, 1, 2}:
            raise ValueError('each train/validation fold must contain all three classes; change groups or folds')
        fold_reports.append({'train_groups': sorted(set(groups[train])),
                             'validation_groups': sorted(set(groups[validation]))})
    pipeline = Pipeline([('scale', StandardScaler()),
                         ('svm', SVC(kernel='rbf', class_weight='balanced', probability=False))])
    search = GridSearchCV(pipeline, {'svm__C': c_values, 'svm__gamma': gamma_values},
                          scoring='f1_macro', cv=splits, n_jobs=1, error_score='raise', refit=True)
    search.fit(x, y)
    trials = [{'parameters': p, 'mean_macro_f1': float(mean), 'std_macro_f1': float(std)}
              for p, mean, std in zip(search.cv_results_['params'], search.cv_results_['mean_test_score'],
                                      search.cv_results_['std_test_score'])]
    report = {'samples': len(y), 'counts': {str(k): int((y == k).sum()) for k in (0, 1, 2)},
              'folds': fold_reports, 'seed': seed, 'best_parameters': search.best_params_,
              'best_cv_macro_f1': float(search.best_score_), 'trials': trials,
              'scope': 'Conditional classification of unambiguous matched proposals; tuning CV, not final evaluation.'}
    return SVMModel(search.best_estimator_, fingerprint, tuple(sorted(set(groups)))), report


def save_model(model: SVMModel, report: dict, directory: Path) -> None:
    import joblib
    import sklearn
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    artifact = directory / 'model.joblib'
    joblib.dump(model.pipeline, artifact)
    metadata = {'version': 1, 'feature_version': FEATURE_VERSION, 'features': list(FEATURE_NAMES),
                'fingerprint': model.fingerprint, 'train_groups': list(model.train_groups),
                'sklearn_version': sklearn.__version__, 'numpy_version': np.__version__,
                'sha256': hashlib.sha256(artifact.read_bytes()).hexdigest(), 'training': report}
    (directory / 'metadata.json').write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding='utf-8')


def load_model(directory: Path) -> SVMModel:
    """Load a locally trusted model; hashes detect corruption, not malicious pickle."""
    import joblib
    import sklearn
    directory = Path(directory)
    metadata = json.loads((directory / 'metadata.json').read_text(encoding='utf-8'))
    if (metadata['version'] != 1 or metadata['feature_version'] != FEATURE_VERSION
            or metadata['features'] != list(FEATURE_NAMES)
            or metadata['sklearn_version'] != sklearn.__version__
            or metadata['numpy_version'] != np.__version__):
        raise ValueError('model feature schema or dependency version mismatch')
    artifact = directory / 'model.joblib'
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != metadata['sha256']:
        raise ValueError('model hash mismatch')
    pipeline = joblib.load(artifact)
    if list(pipeline.classes_) != [0, 1, 2] or pipeline.n_features_in_ != len(FEATURE_NAMES):
        raise ValueError('invalid model classes or feature count')
    return SVMModel(pipeline, metadata['fingerprint'], tuple(metadata['train_groups']))
