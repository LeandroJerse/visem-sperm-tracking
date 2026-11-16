"""Temporal preparation followed by the unchanged native classical detector."""
import numpy as np
from algoritmos.temporal.agregacao import aggregate
from algoritmos.hibridos.comum import classic_result


def predict(frames: list[np.ndarray], target_index: int, native_config: dict,
            temporal_config: dict, family: str) -> dict:
    if family not in ('limiarizacao','blobs','watershed') or native_config.get('family') != family or temporal_config.get('family') != family:
        raise ValueError('unsupported or mismatched temporal family')
    if temporal_config.get('variant') != 'classico':
        raise ValueError('classical temporal variant required')
    image, diagnostic = aggregate(frames, target_index, temporal_config)
    result = classic_result(image, native_config, family)
    return dict(boxes=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura]
                                for d in result.deteccoes],float).reshape(-1,4),
                labels=np.array([int(d.classe) for d in result.deteccoes],int),
                scores=None, label_semantics='native_classes', temporal=diagnostic)
