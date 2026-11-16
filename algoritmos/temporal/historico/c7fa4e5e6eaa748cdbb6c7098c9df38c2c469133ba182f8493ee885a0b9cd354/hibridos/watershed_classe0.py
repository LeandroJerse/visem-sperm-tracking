"""Watershed proposals with a binary SVM specialized in original annotation class 0."""
import numpy as np
from .learning import estimator
from .features import describe
from .proposals import suppress
from . import watershed as proposals, comum


def train(records,options,config,threshold,nms,review=False):
    comum.validate_family(config,'watershed')
    if not records or any(r['split']!='train' for r in records):raise ValueError('training participants only')
    dimensions=20 if options['features']=='compact' else 308
    xs=[];ys=[];counts={'positive0':0,'non_target':0,'reviewed_negative':0}
    for r in records:
        labels=r['labels'];annotated=np.flatnonzero(np.isin(labels,[0,1,2]));background=np.flatnonzero(labels==3)
        rng=np.random.default_rng(42+int(r['group'])*10000+r['frame'])
        background=rng.choice(background,min(len(background),max(20,3*np.sum(labels==0))),replace=False)
        indices=np.r_[annotated,background];y=(labels[indices]==0).astype(int)
        xs.append(r['features'][indices,:dimensions]);ys.append(y)
        counts['positive0']+=int(y.sum());counts['non_target']+=int((y==0).sum())
        for key in ('extra_negatives','review_negatives') if review else ('extra_negatives',):
            extra=r.get(key,np.empty((0,308)))[:,:dimensions];xs.append(extra);ys.append(np.zeros(len(extra),int))
            counts['non_target']+=len(extra)
            if key=='review_negatives':counts['reviewed_negative']+=len(extra)
    x=np.concatenate(xs);y=np.concatenate(ys)
    if set(y.tolist())!={0,1}:raise ValueError('need both target and non-target examples')
    acceptance=estimator(options).fit(x,y)
    return {'acceptance':acceptance,'dimensions':dimensions,'options':dict(options),'config':dict(config),
            'groups':sorted({r['group'] for r in records}),'threshold':float(threshold),'nms':float(nms),
            'review':bool(review),'schema':'watershed_class0_v1','counts':counts}


def predict_record(record,model,threshold=None,nms=None,scores=None):
    threshold=model['threshold'] if threshold is None else threshold;nms=model['nms'] if nms is None else nms
    if not np.isfinite(threshold) or not 0<=nms<=1:raise ValueError('invalid inference parameters')
    features=record['features'][:,:model['dimensions']]
    if not len(features):return np.empty((0,4)),np.empty(0,int),np.empty(0)
    scores=model['acceptance'].decision_function(features) if scores is None else scores
    if len(scores)!=len(features):raise ValueError('score length mismatch')
    indices=np.flatnonzero(scores>=threshold)
    selected=suppress(record['boxes'][indices],scores[indices],nms)
    indices=indices[np.asarray(sorted(selected),int)]
    return record['boxes'][indices],np.zeros(len(indices),int),scores[indices]


def predict(image,model):
    boxes=proposals.generate_candidates(image,model['config'])
    return predict_record({'boxes':boxes,'features':describe(image,boxes)},model)


def load_model(directory):
    model=comum.load_model(directory,'watershed')
    if model.get('schema')!='watershed_class0_v1':raise ValueError('unsupported model schema')
    return model
