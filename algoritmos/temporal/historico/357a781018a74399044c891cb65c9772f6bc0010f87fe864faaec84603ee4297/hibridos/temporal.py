"""Temporal input adapter; each native hybrid keeps its own model and classes."""
import numpy as np
from algoritmos.temporal.agregacao import aggregate
from . import limiarizacao, blobs, blobs_recuperacao, blobs_classe0, watershed, watershed_classe0

PIPELINES = {'algoritmos.hibridos.limiarizacao': ('limiarizacao',limiarizacao),
             'algoritmos.hibridos.blobs': ('blobs',blobs),
             'algoritmos.hibridos.blobs_recuperacao': ('blobs',blobs_recuperacao),
             'algoritmos.hibridos.blobs_classe0': ('blobs',blobs_classe0),
             'algoritmos.hibridos.watershed': ('watershed',watershed),
             'algoritmos.hibridos.watershed_classe0': ('watershed',watershed_classe0)}


def predict(frames: list[np.ndarray], target_index: int, model: dict,
            temporal_config: dict, family: str, loader: str | None = None) -> dict:
    loader = loader or f'algoritmos.hibridos.{family}'
    if loader not in PIPELINES or PIPELINES[loader][0] != family or model.get('config',{}).get('family') != family or temporal_config.get('family') != family:
        raise ValueError('unsupported or mismatched temporal family')
    if temporal_config.get('variant') != 'hibrido':
        raise ValueError('hybrid temporal variant required')
    image, diagnostic = aggregate(frames, target_index, temporal_config)
    binary = model.get('schema') in ('blobs_class0_v1','watershed_class0_v1')
    if binary != loader.endswith('_classe0') or (binary and model['schema'] != family+'_class0_v1'):
        raise ValueError('loader/model schema mismatch')
    if family == 'blobs' and not binary and ((model['config'].get('schema') == 'recovery_v1') != (loader == 'algoritmos.hibridos.blobs_recuperacao')):
        raise ValueError('recovery configuration requires its native pipeline')
    boxes, labels, scores = PIPELINES[loader][1].predict(image, model)
    return dict(boxes=boxes.copy(), labels=labels.copy(), scores=scores.copy(),
                label_semantics='individual_only' if binary else 'native_classes',
                training_target_classes=[0] if binary else [0,1,2], temporal=diagnostic)
