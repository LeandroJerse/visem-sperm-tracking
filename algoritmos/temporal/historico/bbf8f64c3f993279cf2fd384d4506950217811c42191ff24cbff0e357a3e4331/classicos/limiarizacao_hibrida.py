"""Inspectable threshold proposals, with optional SVM classification.

No file access, annotations, training or parameter search occurs here.
The historical detector is unchanged. All intensity features use the original
grayscale image; morphology affects only the proposal mask.
"""

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Protocol

import cv2
import numpy as np

from .classificacao import ConfiguracaoArea
from .comum import Caixa, ClasseObjeto, Deteccao, MedidasObjeto, ResultadoDeteccao
from .limiarizacao import (
    ConfiguracaoLimiarizacao, ConfiguracaoMorfologia, _aplicar_morfologia, _imagem_cinza,
)


FEATURE_NAMES = ('area', 'aspect_ratio', 'extent', 'mean_intensity',
                 'std_intensity', 'circularity', 'local_contrast')
FEATURE_VERSION = 1


@dataclass(frozen=True)
class SegmentationConfig:
    base: ConfiguracaoLimiarizacao
    method: str = 'base'
    window_size: int = 31
    offset: float = 0.0
    gaussian_size: int = 0
    background_size: int = 0
    contrast_radius: int = 3

    def __post_init__(self):
        if not isinstance(self.base, ConfiguracaoLimiarizacao):
            raise TypeError('base must be ConfiguracaoLimiarizacao')
        if self.method not in ('base', 'adaptive_gaussian'):
            raise ValueError('method must be base or adaptive_gaussian')
        for name in ('window_size', 'gaussian_size', 'background_size', 'contrast_radius'):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f'{name} must be a nonnegative integer')
            if name != 'contrast_radius' and value and value % 2 == 0:
                raise ValueError(f'{name} must be odd')
        if self.window_size < 3 or self.contrast_radius < 1:
            raise ValueError('window_size >= 3 and contrast_radius >= 1 required')
        for size in (self.gaussian_size, self.background_size):
            if size != 0 and size < 3:
                raise ValueError('filter size must be zero (disabled) or >= 3')
        if isinstance(self.offset, bool) or not isinstance(self.offset, (int, float)) or not math.isfinite(self.offset):
            raise ValueError('offset must be finite')

    @property
    def fingerprint(self) -> str:
        payload = {'config': asdict(self), 'features': FEATURE_NAMES, 'feature_version': FEATURE_VERSION}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()

    @classmethod
    def from_dict(cls, data: dict):
        values = dict(data)
        base = dict(values.pop('base'))
        for name in ('abertura', 'fechamento'):
            base[name] = ConfiguracaoMorfologia(**base[name])
        base['classificacao'] = ConfiguracaoArea(**base['classificacao'])
        return cls(base=ConfiguracaoLimiarizacao(**base), **values)


@dataclass(frozen=True)
class Candidate:
    component_id: int
    detection: Deteccao
    features: tuple[float, ...]
    reason: str


@dataclass(frozen=True)
class Inspection:
    config: SegmentationConfig
    width: int
    height: int
    threshold: float | None
    candidates: tuple[Candidate, ...]
    masks: dict[str, np.ndarray]
    processed: np.ndarray

    @property
    def accepted(self):
        return tuple(c for c in self.candidates if c.reason == 'accepted')

    @property
    def features(self):
        return np.asarray([c.features for c in self.accepted], dtype=np.float64).reshape(-1, len(FEATURE_NAMES))


class Classifier(Protocol):
    def predict(self, features: np.ndarray, fingerprint: str) -> np.ndarray: ...


def inspect_image(image: np.ndarray, config: SegmentationConfig) -> Inspection:
    """Return every final-mask component, including area-filter rejections.

Background correction is a grayscale morphological opening subtracted from
the image (white top-hat), not rolling-ball. Dark polarity is inverted for
this operation and restored before thresholding. Kernel sizes are explicit.
"""
    if not isinstance(config, SegmentationConfig):
        raise TypeError('config must be SegmentationConfig')
    gray = _imagem_cinza(image)
    processed = gray.copy()
    base = config.base
    if config.background_size:
        oriented = processed if base.polaridade == 'claro' else 255 - processed
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (config.background_size,) * 2)
        background = cv2.morphologyEx(oriented, cv2.MORPH_OPEN, kernel)
        oriented = cv2.subtract(oriented, background)
        processed = oriented if base.polaridade == 'claro' else 255 - oriented
    if config.gaussian_size:
        processed = cv2.GaussianBlur(processed, (config.gaussian_size,) * 2, 0)
    kind = cv2.THRESH_BINARY if base.polaridade == 'claro' else cv2.THRESH_BINARY_INV
    if config.method == 'adaptive_gaussian':
        threshold = None
        mask = cv2.adaptiveThreshold(processed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    kind, config.window_size, float(config.offset))
    else:
        if base.metodo == 'otsu':
            kind |= cv2.THRESH_OTSU
        threshold, mask = cv2.threshold(processed, base.limiar_manual or 0, 255, kind)
    opened = _aplicar_morfologia(mask, base.abertura, cv2.MORPH_OPEN)
    final = _aplicar_morfologia(opened, base.fechamento, cv2.MORPH_CLOSE)
    count, labels, stats, centers = cv2.connectedComponentsWithStats(final, connectivity=base.conectividade)
    height, width = gray.shape
    candidates = []
    for component in range(1, count):
        x, y, w, h, area = map(int, stats[component])
        region = labels[y:y+h, x:x+w] == component
        intensities = gray[y:y+h, x:x+w][region]
        mean, std = float(intensities.mean()), float(intensities.std())
        # Padding makes contours well-defined for objects touching crop borders.
        contour_mask = np.pad(region.astype(np.uint8), 1)
        contours, _ = cv2.findContours(contour_mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        perimeter = sum(cv2.arcLength(c, True) for c in contours)
        circularity = min(1.0, 4 * math.pi * area / perimeter**2) if perimeter else 0.0
        radius = config.contrast_radius
        x0, y0, x1, y1 = max(0, x-radius), max(0, y-radius), min(width, x+w+radius), min(height, y+h+radius)
        background_pixels = gray[y0:y1, x0:x1][labels[y0:y1, x0:x1] == 0]
        contrast = (mean - float(background_pixels.mean())) / 255 if background_pixels.size else 0.0
        if base.polaridade == 'escuro':
            contrast = -contrast
        measures = MedidasObjeto(area, float(centers[component, 0]), float(centers[component, 1]),
                                 w*h, max(w, h)/min(w, h), area/(w*h), mean)
        detection = Deteccao(base.classificacao.classificar(area), Caixa(x, y, w, h), measures)
        reason = ('area_below_minimum' if area < base.area_minima else
                  'area_above_maximum' if base.area_maxima is not None and area > base.area_maxima else 'accepted')
        features = (float(area), measures.alongamento, measures.ocupacao, mean, std, circularity, contrast)
        candidates.append(Candidate(component, detection, features, reason))
    candidates.sort(key=lambda c: (c.detection.caixa.y, c.detection.caixa.x))
    return Inspection(config, width, height, threshold, tuple(candidates),
                      {'threshold': mask, 'opened': opened, 'final': final}, processed)


def classify_candidates(inspection: Inspection, model: Classifier | None = None) -> ResultadoDeteccao:
    candidates = inspection.accepted
    if model is None:
        detections = tuple(c.detection for c in candidates)
    else:
        labels = model.predict(inspection.features, inspection.config.fingerprint)
        if len(labels) != len(candidates) or not np.isin(labels, [0, 1, 2]).all():
            raise ValueError('SVM returned invalid classes or prediction count')
        detections = tuple(Deteccao(ClasseObjeto(int(label)), c.detection.caixa, c.detection.medidas)
                           for c, label in zip(candidates, labels))
    return ResultadoDeteccao('limiarizacao_svm' if model else 'limiarizacao_aprimorada',
                            inspection.width, inspection.height, detections, inspection.threshold)
