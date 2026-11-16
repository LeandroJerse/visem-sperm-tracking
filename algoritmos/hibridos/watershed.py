"""Independent watershed + SVM algorithm: proposals, training and inference."""
from . import comum
from .recuperacao import augment, validate_mode
from .filtragem import filter_candidates

FAMILY = 'watershed'


def generate_candidates(image, config):
    """Generate candidates exclusively with this algorithm's detector."""
    if 'pequenos' in config:
        from .pequenos import candidates
        return candidates(image,config,FAMILY,generate_candidates)
    mode = validate_mode(config)
    baseline = comum.propose(image, config, FAMILY)
    variants = [{'method': 'adaptive', 'offset': -5, 'closing': 0,
                'min_area': 8, 'max_area': 900, 'margin': 0, 'distance': 3}]
    candidates = augment(image, baseline, FAMILY, mode, variants)
    if 'recovery_filter' in config:
        return filter_candidates(image, candidates, baseline, config['recovery_filter'])
    return candidates


def train(records, options, config, threshold):
    """Fit this algorithm's SVMs on explicitly marked training records only."""
    return comum.train(records, options, config, threshold, FAMILY)


def load_model(directory):
    """Load this algorithm's trusted local model; reject other families."""
    from pathlib import Path
    if Path(directory).is_file():
        from .pequenos import load_model as load_small
        return load_small(directory,FAMILY)
    return comum.load_model(directory, FAMILY)


def predict(image, model):
    """Run the complete independent pipeline; return boxes, classes, margins."""
    if model.get('schema')=='small_individuals_v1':
        from .pequenos import predict as small_predict
        if model['family']!=FAMILY:raise ValueError('family mismatch')
        return small_predict(image,model,generate_candidates)
    comum.validate_family(model['config'], FAMILY)
    return comum.classify(image, generate_candidates(image, model['config']), model)
