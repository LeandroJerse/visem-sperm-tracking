"""Explicit reference loading and temporal dispatch for blobs only."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import numpy as np

from algoritmos.classicos import temporal as classical
from algoritmos.hibridos import temporal as hybrid
from algoritmos.hibridos import blobs as native
from algoritmos.classicos.blobs import configuracao_de_dict
from algoritmos.classicos.variantes_blobs import validar_preprocessamento, configuracao_escala_de_dict
from algoritmos.classicos.caixas_blobs import configuracao_caixa_de_dict
from algoritmos.hibridos import blobs_recuperacao, blobs_classe0
from .frames import file_digest

FAMILY = 'blobs'
LOADERS = {'algoritmos.hibridos.blobs':native, 'algoritmos.hibridos.blobs_recuperacao':blobs_recuperacao, 'algoritmos.hibridos.blobs_classe0':blobs_classe0}


def config_digest(config: dict) -> str:
    return hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',',':'),
                                    ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def _validate_reference(reference):
    if not isinstance(reference,dict) or reference.get('family') != FAMILY:
        raise ValueError('blobs reference required')
    if not isinstance(reference.get('id'),str) or not reference['id']:
        raise ValueError('complete reference ID required')
    config = reference.get('config',{})
    if config.get('family') != FAMILY or config_digest(config) != reference.get('config_sha256'):
        raise ValueError('reference configuration mismatch')
    allowed = ('native_classic',) if reference.get('variant')=='classico' else tuple(LOADERS)
    if reference.get('variant') not in ('classico','hibrido') or reference.get('loader') not in allowed:
        raise ValueError('unsupported variant or loader')
    if reference['variant']=='classico':
        try:
            item=config['classic']
            validar_preprocessamento(item['preprocessamento'])
            configuracao_caixa_de_dict(item['caixa'])
            method=item.get('metodo','simpleblob')
            if method=='simpleblob':configuracao_de_dict(item['parametros'])
            else:configuracao_escala_de_dict(method,item['parametros'])
        except (KeyError,TypeError,ValueError) as error:
            raise ValueError('invalid native classical parameters') from error


def _load_hybrid(reference):
    required=('model_path','model_sha256','metadata_sha256')
    if any(not isinstance(reference.get(key),str) or not reference[key] for key in required):
        raise ValueError('hybrid artifact path and hashes required')
    directory=Path(reference['model_path'])
    if file_digest(directory/'model.joblib') != reference['model_sha256']:
        raise ValueError('model artifact hash mismatch')
    if file_digest(directory/'model.json') != reference['metadata_sha256']:
        raise ValueError('model metadata hash mismatch')
    # The allowlisted native loader also checks source/version provenance.
    model=LOADERS[reference['loader']].load_model(directory)
    binary=model.get('schema')=='blobs_class0_v1'
    if binary != (reference['loader']=='algoritmos.hibridos.blobs_classe0'):
        raise ValueError('loader/model schema mismatch')
    if not binary and ((model['config'].get('schema')=='recovery_v1') != (reference['loader']=='algoritmos.hibridos.blobs_recuperacao')):
        raise ValueError('recovery configuration requires its native loader')
    if model['config'] != reference['config']:
        raise ValueError('model/reference configuration mismatch')
    return model


def load_reference(reference: dict) -> dict:
    """Load a trusted local reference, never importing an arbitrary loader name."""
    _validate_reference(reference)
    result=deepcopy(reference)
    # Runtime state cannot be injected through a serialized reference.
    result.pop('_model',None)
    if result['variant']=='hibrido':
        result['_model']=_load_hybrid(result)
    result['_loaded']=True
    return result


def predict_window(frames: list[np.ndarray], target_index: int, reference: dict, config: dict) -> dict:
    _validate_reference(reference)
    if not reference.get('_loaded'):
        raise ValueError('call load_reference first')
    for key,expected in [('family',FAMILY),('variant',reference['variant']),('reference_id',reference['id'])]:
        if config.get(key) != expected:
            raise ValueError(f'temporal {key} mismatch')
    if reference['variant']=='classico':
        result=classical.predict(frames,target_index,reference['config'],config,FAMILY)
    else:
        model=reference.get('_model')
        if model is None or model['config'] != reference['config']:
            raise ValueError('loaded model/reference mismatch')
        result=hybrid.predict(frames,target_index,model,config,FAMILY,loader=reference['loader'])
    boxes,labels=result['boxes'],result['labels']
    height,width=frames[target_index].shape[:2]
    if (boxes.shape != (len(labels),4) or not np.isfinite(boxes).all()
            or not np.isin(labels,[0,1,2]).all() or np.any(boxes[:,:2]<0)
            or np.any(boxes[:,2:]<=0) or np.any(boxes[:,0]+boxes[:,2]>width+1e-6)
            or np.any(boxes[:,1]+boxes[:,3]>height+1e-6)):
        raise ValueError('invalid native detection geometry/classes')
    if result['scores'] is not None and (result['scores'].shape != (len(labels),) or not np.isfinite(result['scores']).all()):
        raise ValueError('invalid native scores')
    result.update(reference_id=reference['id'],family=FAMILY,variant=reference['variant'],target_index=target_index)
    return result
