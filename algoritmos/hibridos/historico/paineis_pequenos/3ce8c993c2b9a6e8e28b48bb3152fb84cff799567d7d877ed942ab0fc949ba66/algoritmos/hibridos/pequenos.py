"""Opt-in small-object inference; each call belongs to exactly one family."""
from copy import deepcopy
import numpy as np
from pathlib import Path
import json,hashlib
from importlib.metadata import version
from algoritmos.classicos.pequenos import generate_proposals,recover_boxes,merge_proposals
from .features import describe


def candidates(image,config,family,legacy):
    base=deepcopy(config);settings=base.pop('pequenos')
    if base.get('family')!=family:raise ValueError('family mismatch')
    if family=='blobs' and settings.get('loader') in ('algoritmos.hibridos.blobs_recuperacao','algoritmos.hibridos.blobs_classe0'):
        from .blobs_recuperacao import propose
        boxes=propose(image,base)[0]
    else:boxes=legacy(image,base)
    if settings.get('profile') is not None:
        boxes=merge_proposals(boxes,generate_proposals(image,family,settings['profile'])['boxes'])
    return recover_boxes(boxes,image.shape[:2],settings.get('box_scale',1.))


def predict(image,model,generator):
    from .individuos_temporal import predict_record
    boxes=generator(image,model['config'])
    return predict_record(dict(boxes=boxes,features=describe(image,boxes)),model)


def load_model(path,family):
    import joblib
    path=Path(path);metadata=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    def digest(file):
        with file.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
    if digest(path)!=metadata['sha256']:raise ValueError('small model hash mismatch')
    model=joblib.load(path)
    if model.get('schema')!='small_individuals_v1' or model['family']!=family or model['config']['family']!=family:raise ValueError('small model family/schema mismatch')
    root=Path(__file__).resolve().parents[2]
    for name,h in model['runtime_hashes'].items():
        source=(root/name).resolve()
        if not source.is_relative_to(root) or digest(source)!=h:raise ValueError('small model runtime changed')
    for name,v in model['runtime_versions'].items():
        if version(name)!=v:raise ValueError('small model environment changed')
    return model
