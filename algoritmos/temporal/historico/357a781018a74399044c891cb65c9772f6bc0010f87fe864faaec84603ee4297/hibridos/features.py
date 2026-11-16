"""Candidate appearance and conservative annotation-relative label assignment."""
import cv2
import numpy as np
from skimage.feature import hog
from .proposals import gray, overlap

FEATURE_VERSION = 1
COMPACT_SIZE = 20


def describe(image, boxes):
    source = gray(image)
    rows = []
    for x, y, w, h in np.asarray(boxes).reshape(-1, 4):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(source.shape[1], int(np.ceil(x+w))), min(source.shape[0], int(np.ceil(y+h)))
        patch = source[y0:y1, x0:x1]
        if not patch.size:
            raise ValueError('box outside image')
        resized = cv2.resize(patch, (24, 24), interpolation=cv2.INTER_AREA).astype(float)/255
        surround = source[max(0,y0-5):min(source.shape[0],y1+5), max(0,x0-5):min(source.shape[1],x1+5)]
        gradients = np.hypot(*np.gradient(resized))
        center = resized[8:16, 8:16]
        geometric = [np.log1p(w*h), w/h, w, h, resized.mean(), resized.std(),
                     *np.quantile(resized, [.1, .25, .5, .75, .9]), center.mean(), center.std(),
                     resized.mean()-surround.mean()/255, gradients.mean(), gradients.std(),
                     np.mean(gradients > .1), resized.max()-resized.min(),
                     np.mean(resized > resized.mean()+resized.std()),
                     np.mean(resized < resized.mean()-resized.std())]
        descriptor = hog(resized, orientations=8, pixels_per_cell=(6, 6), cells_per_block=(2, 2))
        rows.append(np.r_[geometric, descriptor])
    return np.array(rows, float).reshape(-1, COMPACT_SIZE+288)


def assign(boxes, annotations):
    """3 = background relative to annotations; -1 = ambiguous. Not biological truth.

    Negatives require no overlap with boxes expanded by 50%. Missing annotation
    files must be rejected by the caller. Audit annotation completeness first.
    Multiple positive proposals per object are allowed; competing objects are not.
    """
    boxes = np.asarray(boxes).reshape(-1, 4)
    annotations = np.asarray(annotations).reshape(-1, 5)
    labels = np.full(len(boxes), -1, dtype=int)
    if not len(annotations):
        return labels
    hits = overlap(boxes, annotations[:, 1:]) >= .5
    expanded = annotations[:, 1:].copy().astype(float)
    expanded[:, :2] -= expanded[:, 2:]*.25
    expanded[:, 2:] *= 1.5
    isolated = overlap(boxes, expanded).max(axis=1) == 0
    labels[isolated] = 3
    single = hits.sum(axis=1) == 1
    labels[single] = annotations[hits[single].argmax(axis=1), 0].astype(int)
    return labels
