"""Image-only proposal generators; historical algorithms remain unchanged."""
import cv2
import numpy as np
from scipy import ndimage as ndi
from skimage.feature import blob_dog, blob_log, peak_local_max
from skimage.filters import threshold_sauvola
from skimage.segmentation import watershed


def overlap(boxes, other):
    boxes = np.asarray(boxes, float).reshape(-1, 4)
    other = np.asarray(other, float).reshape(-1, 4)
    start = np.maximum(boxes[:, None, :2], other[None, :, :2])
    stop = np.minimum((boxes[:, :2]+boxes[:, 2:])[:, None],
                      (other[:, :2]+other[:, 2:])[None])
    intersection = np.maximum(stop-start, 0).prod(axis=2)
    return intersection / np.maximum(boxes[:, 2:].prod(axis=1)[:, None]
                                    + other[:, 2:].prod(axis=1)[None]-intersection, 1e-12)


def suppress(boxes, scores, threshold=.5):
    order = np.argsort(-np.asarray(scores), kind='stable')
    keep = []
    while len(order):
        index = int(order[0]); keep.append(index)
        order = order[1:]
        if len(order):
            order = order[overlap(np.asarray(boxes)[[index]], np.asarray(boxes)[order])[0] <= threshold]
    return np.asarray(keep, dtype=int)


def gray(image):
    if image.dtype != np.uint8 or image.ndim not in (2, 3):
        raise ValueError('expected uint8 gray or BGR image')
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()


def generate(image, config):
    source = gray(image)
    if not source.size or source.max() == source.min():
        return np.empty((0, 4), dtype=float)
    family = config['family']
    if family not in ('limiarizacao', 'blobs', 'watershed'):
        raise ValueError('unknown family')
    processed = source
    if config.get('contrast') == 'clahe':
        processed = cv2.createCLAHE(clipLimit=2., tileGridSize=(8, 8)).apply(processed)
    if config.get('dark', False):
        processed = 255 - processed
    if config.get('background', False):
        background = cv2.GaussianBlur(processed, (0, 0), 15).astype(float)
        processed = np.clip(processed.astype(float)-background+128, 0, 255).astype(np.uint8)
    processed = cv2.GaussianBlur(processed, (3, 3), 0)
    boxes = []
    if family == 'blobs':
        backend = blob_log if config.get('method') == 'log' else blob_dog
        arguments = {'min_sigma': config.get('sigma_min', 2.), 'max_sigma': config.get('sigma_max', 8.),
                     'threshold': config.get('response', .03), 'overlap': .5, 'exclude_border': False}
        if backend == blob_log:
            arguments['num_sigma'] = 6
        else:
            arguments['sigma_ratio'] = 1.6
        for y, x, sigma in backend(processed.astype(float)/255, **arguments):
            radius = np.sqrt(2)*sigma
            boxes.append((x-radius, y-radius, 2*radius, 2*radius))
    else:
        method = config.get('method', 'otsu')
        if method == 'adaptive':
            mask = cv2.adaptiveThreshold(processed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 31, config.get('offset', -7)) > 0
        elif method == 'sauvola':
            # Invert so Sauvola's dark-foreground convention selects bright heads.
            inverse = 255-processed
            mask = inverse < threshold_sauvola(inverse, window_size=31, k=.15)
        elif method == 'otsu':
            threshold = cv2.threshold(processed, 0, 255, cv2.THRESH_BINARY+cv2.THRESH_OTSU)[0]
            mask = processed > np.clip(threshold+config.get('offset', 0), 0, 255)
        else:
            raise ValueError('unknown threshold method')
        closing = config.get('closing', 3)
        if closing:
            mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE,
                                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (closing, closing))) > 0
        labels, _ = ndi.label(mask)
        if family == 'watershed':
            distance = ndi.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
            points = peak_local_max(distance, min_distance=config.get('distance', 5),
                                    threshold_abs=1, labels=labels, exclude_border=False)
            markers = np.zeros(mask.shape, dtype=np.int32)
            for number, (y, x) in enumerate(points, 1):
                markers[y, x] = number
            # Regions without a qualifying peak receive a deterministic fallback.
            marker_id = len(points)
            for label, slices in enumerate(ndi.find_objects(labels), 1):
                region = labels[slices] == label
                if not np.any(markers[slices][region]):
                    local = np.where(region, distance[slices], -1)
                    y, x = np.unravel_index(np.argmax(local), local.shape)
                    marker_id += 1
                    markers[slices][y, x] = marker_id
            labels = watershed(-distance, markers, mask=mask)
        for number, slices in enumerate(ndi.find_objects(labels), 1):
            if slices is None:
                continue
            area = np.count_nonzero(labels[slices] == number)
            if config.get('min_area', 12) <= area <= config.get('max_area', 2500):
                ys, xs = slices
                boxes.append((xs.start, ys.start, xs.stop-xs.start, ys.stop-ys.start))
    if not boxes:
        return np.empty((0, 4), float)
    boxes = np.array(boxes, dtype=float)
    centers = boxes[:, :2]+boxes[:, 2:]/2
    sizes = boxes[:, 2:]*config.get('scale', 1.)+2*config.get('margin', 3.)
    lower = np.maximum(np.floor(centers-sizes/2), 0)
    upper = np.minimum(np.ceil(centers+sizes/2), (source.shape[1], source.shape[0]))
    boxes = np.column_stack((lower, upper-lower))
    return boxes[(boxes[:, 2:] > 0).all(axis=1)]


def classic(image, family, item):
    if family == 'limiarizacao':
        from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig
        from algoritmos.classicos.limiarizacao import detectar
        return detectar(image, SegmentationConfig.from_dict({'base': item['parametros']}).base)
    if family == 'blobs':
        from scripts.blobs.executar_rodada import preparar_detector
        from algoritmos.classicos.variantes_blobs import aplicar_preprocessamento
        from algoritmos.classicos.caixas_blobs import adaptar_caixas, configuracao_caixa_de_dict
        config, detector = preparar_detector(item)
        result = detector(aplicar_preprocessamento(image, item['preprocessamento']), config)
        return adaptar_caixas(result, configuracao_caixa_de_dict(item['caixa']))
    from algoritmos.classicos.variantes_watershed import configuracao_de_dict, inspecionar
    return inspecionar(image, configuracao_de_dict(item['parametros']))[0].resultado
