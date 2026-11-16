"""Per-family learned acceptance of individuals 0/2; no experiment imports."""
import numpy as np
from sklearn.dummy import DummyClassifier
from .learning import estimator
from .features import describe
from .proposals import suppress
from . import limiarizacao,blobs,blobs_recuperacao,watershed

TRAIN_GROUPS={'11','15','19','21','22','23','35','36','60'}


def proposals(image,config,loader):
    family=config.get('family')
    if family=='blobs' and loader in ('algoritmos.hibridos.blobs_recuperacao','algoritmos.hibridos.blobs_classe0'):
        return blobs_recuperacao.propose(image,config)[0]
    modules={'limiarizacao':limiarizacao,'blobs':blobs,'watershed':watershed}
    if family not in modules:raise ValueError('unknown family')
    return modules[family].generate_candidates(image,config)


def fit_individual_filter(records: list[dict], options: dict, family: str) -> dict:
    if family not in ('limiarizacao','blobs','watershed'):raise ValueError('unknown family')
    if not records or any(r['split']!='train' or r['group'] not in TRAIN_GROUPS for r in records):raise ValueError('only development training groups accepted')
    dimensions=20 if options['features']=='compact' else 308
    xs=[];ys=[];class_x=[];class_y=[];counts=dict(positive0=0,positive2=0,negative=0,ignored=0)
    for record in records:
        labels=np.asarray(record['labels']);features=np.asarray(record['features'])[:,:dimensions]
        if features.shape!=(len(labels),dimensions) or not np.isfinite(features).all():raise ValueError('invalid training features')
        if not np.isin(labels,[-1,0,1,2,3]).all():raise ValueError('invalid training labels')
        annotated=np.flatnonzero(np.isin(labels,[0,1,2]));background=np.flatnonzero(labels==3)
        positive=np.isin(labels,[0,2]);rng=np.random.default_rng(42+int(record['group'])*10000+record['frame'])
        background=rng.choice(background,min(len(background),max(20,3*int(positive.sum()))),replace=False)
        selected=np.r_[annotated,background];xs.append(features[selected]);ys.append(positive[selected].astype(int))
        class_x.append(features[annotated]);class_y.append(labels[annotated])
        counts['positive0']+=int(np.sum(labels[selected]==0));counts['positive2']+=int(np.sum(labels[selected]==2))
        counts['negative']+=int(np.sum(~positive[selected]));counts['ignored']+=int(np.sum(labels==-1))
    x=np.concatenate(xs);y=np.concatenate(ys)
    if set(y.tolist())!={0,1}:raise ValueError('both individuals and negatives required')
    acceptance=estimator(options).fit(x,y);classification=None
    if options.get('classify',True):
        cx=np.concatenate(class_x);cy=np.concatenate(class_y)
        classification=(DummyClassifier(strategy='most_frequent') if len(np.unique(cy))==1 else estimator(options)).fit(cx,cy)
    return dict(schema='temporal_individuals_v1',family=family,acceptance=acceptance,classification=classification,
                dimensions=dimensions,options=dict(options),groups=sorted({r['group'] for r in records}),counts=counts,
                threshold=0.,nms=float(options.get('nms',.5)),training_target_classes=[0,2],
                label_semantics='native_classes' if classification is not None else 'individual_only')


def predict_record(record,model,threshold=None,scores=None):
    cut=model['threshold'] if threshold is None else threshold
    features=record['features'][:,:model['dimensions']]
    if not len(features):return np.empty((0,4)),np.empty(0,int),np.empty(0)
    scores=model['acceptance'].decision_function(features) if scores is None else scores
    indices=np.flatnonzero(scores>=cut)
    labels=model['classification'].predict(features[indices]) if model['classification'] is not None and len(indices) else np.zeros(len(indices),int)
    selected=[]
    for group in ((0,2),(1,)):
        subset=np.flatnonzero(np.isin(labels,group))
        selected.extend(subset[suppress(record['boxes'][indices[subset]],scores[indices[subset]],model['nms'])].tolist())
    selected=np.array(sorted(selected),int);indices=indices[selected]
    return record['boxes'][indices],labels[selected],scores[indices]


def predict(image,model):
    if model['config']['family']!=model['family']:raise ValueError('model family mismatch')
    boxes=proposals(image,model['config'],model['source_loader'])
    return predict_record(dict(boxes=boxes,features=describe(image,boxes)),model)
