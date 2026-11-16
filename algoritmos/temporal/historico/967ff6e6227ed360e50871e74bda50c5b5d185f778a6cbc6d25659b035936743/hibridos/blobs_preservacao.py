"""Independent Blobs branches preserving every original baseline detection."""
import numpy as np
from . import blobs_recuperacao as recovery, comum
from .features import describe
from .proposals import overlap


def combine(base, extra, threshold=.5):
    if not np.isfinite(threshold) or not 0<=threshold<=1:raise ValueError('invalid overlap threshold')
    bb,bl,bs=base;eb,el,es=extra
    keep=np.isin(el,[0,2])
    if len(bb) and len(eb):keep &= overlap(eb,bb).max(axis=1)<=threshold
    return np.concatenate([bb,eb[keep]]),np.concatenate([bl,el[keep]]),np.concatenate([bs,es[keep]])


def validate(model):
    strategy=model['config']['strategy']
    if strategy not in ('base','joint','preserve'):raise ValueError('invalid strategy')
    if model['base']['groups']!=model['groups']:raise ValueError('base groups mismatch')
    if strategy!='base' and model['recovery']['groups']!=model['groups']:raise ValueError('recovery groups mismatch')
    recovery.validate(model['config'])


def predict_records(base_record,extra_record,model):
    validate(model);strategy=model['config']['strategy']
    if strategy=='joint':return recovery.predict_record(extra_record,model['recovery'])
    base=recovery.predict_record(base_record,model['base'])
    if strategy=='base':return base
    mask=np.asarray(extra_record['origin'])==1
    extra={k:extra_record[k][mask] for k in ('boxes','features','origin')}
    return combine(base,recovery.predict_record(extra,model['recovery']))


def predict(image,model):
    validate(model)
    def record(config):
        boxes,detail=recovery.propose(image,config)
        return {'boxes':boxes,'features':describe(image,boxes),'origin':detail['origin']}
    base=record(model['base']['config'])
    extra=None if model['config']['strategy']=='base' else record(model['recovery']['config'])
    return predict_records(base,extra,model)


def load_model(directory):
    model=comum.load_model(directory,'blobs');validate(model);return model
