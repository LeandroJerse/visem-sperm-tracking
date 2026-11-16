"""Image-only filters for recovery proposals; original detector boxes survive."""
import cv2
import numpy as np
from .proposals import gray, overlap


def validate_filter(config):
    defaults = {'iou': .95, 'min_side': 0., 'max_aspect': 1e6, 'min_contrast': 0.}
    if not isinstance(config, dict) or set(config)-set(defaults):
        raise ValueError('unknown recovery filter parameter')
    settings = {**defaults, **config}
    if any(not isinstance(v,(int,float)) or not np.isfinite(v) for v in settings.values()):
        raise ValueError('filter parameters must be finite numbers')
    if not (0 <= settings['iou'] <= 1 and settings['min_side'] >= 0
            and settings['max_aspect'] >= 1 and 0 <= settings['min_contrast'] <= 1):
        raise ValueError('invalid recovery filter range')
    return settings


def contrast_scores(image, boxes):
    """Standard deviation in the original image, in [0,1], via integral images."""
    source = gray(image).astype(np.float64)/255.
    sums, squares = cv2.integral2(source)
    lower = np.clip(np.floor(boxes[:,:2]),0,(source.shape[1],source.shape[0])).astype(int)
    upper = np.clip(np.ceil(boxes[:,:2]+boxes[:,2:]),0,(source.shape[1],source.shape[0])).astype(int)
    x,y = lower.T; right,bottom = upper.T
    area = np.maximum((right-x)*(bottom-y),1)
    total = sums[bottom,right]-sums[y,right]-sums[bottom,x]+sums[y,x]
    squared = squares[bottom,right]-squares[y,right]-squares[bottom,x]+squares[y,x]
    return np.sqrt(np.maximum(squared/area-(total/area)**2,0))


def filter_candidates(image, candidates, baseline, config):
    """Apply shape/contrast and NMS to additions only; deterministic output."""
    settings = validate_filter(config)
    candidates = np.asarray(candidates,float).reshape(-1,4)
    baseline = np.asarray(baseline,float).reshape(-1,4)
    for boxes in (candidates,baseline):
        if not np.isfinite(boxes).all() or np.any(boxes[:,2:] <= 0):
            raise ValueError('boxes must have finite coordinates and positive sizes')
    originals = set(map(tuple,baseline))
    extra = np.array([box for box in candidates if tuple(box) not in originals],float).reshape(-1,4)
    if not len(extra):
        return baseline.copy()
    sizes = extra[:,2:]
    allowed = (sizes.min(axis=1)>=settings['min_side']) & (sizes.max(axis=1)/sizes.min(axis=1)<=settings['max_aspect'])
    extra = extra[allowed]
    if not len(extra):
        return baseline.copy()
    scores = contrast_scores(image,extra)
    allowed = scores>=settings['min_contrast']
    if len(baseline):
        allowed &= overlap(extra,baseline).max(axis=1)<=settings['iou']
    extra,scores=extra[allowed],scores[allowed]
    if not len(extra):
        return baseline.copy()
    # Native greedy NMS, with input-order tie breaking; no arbitrary top-k cap.
    keep=cv2.dnn.NMSBoxes(extra.tolist(),(scores+1.).tolist(),0.,settings['iou'])
    keep=np.sort(np.asarray(keep,int).reshape(-1))
    return np.concatenate((baseline,extra[keep]))
