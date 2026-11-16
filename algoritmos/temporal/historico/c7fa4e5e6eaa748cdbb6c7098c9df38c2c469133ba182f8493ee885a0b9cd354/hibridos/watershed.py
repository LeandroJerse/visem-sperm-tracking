"""Independent watershed + SVM algorithm: proposals, training and inference."""
from . import comum
from .recuperacao import augment, validate_mode
from .filtragem import filter_candidates

FAMILY = 'watershed'


def generate_candidates(image, config):
    """Generate candidates exclusively with this algorithm's detector."""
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
    return comum.load_model(directory, FAMILY)


def predict(image, model):
    """Run the complete independent pipeline; return boxes, classes, margins."""
    comum.validate_family(model['config'], FAMILY)
    return comum.classify(image, generate_candidates(image, model['config']), model)
