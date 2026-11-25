"""Classic detectors (thresholding, blobs, watershed) through the frozen native entry point."""
import numpy as np

from algoritmos.hibridos.comum import classic_result


def detect(image: np.ndarray, config: dict):
    """Returns boxes (N,4) XYWH px and native labels 0/1/2; classic methods have no score."""
    result = classic_result(image, config, config['family'])
    boxes = np.array([[d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura] for d in result.deteccoes],
                     float).reshape(-1, 4)
    labels = np.array([int(d.classe) for d in result.deteccoes], int)
    return boxes, labels
