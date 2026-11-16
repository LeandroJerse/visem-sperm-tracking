"""Grouped individual filter with optional small-positive SVM weights."""
import warnings
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import ConvergenceWarning
from .learning import estimator

TRAIN_GROUPS={'11','15','19','21','22','23','35','36','60'}


def fit_filter(records,options,family):
    if family not in ('limiarizacao','blobs','watershed'):raise ValueError('unknown family')
    if not records or any(r['split']!='train' or r['group'] not in TRAIN_GROUPS for r in records):raise ValueError('development only')
    multiplier=options.get('small_weight',1)
    if multiplier not in (1,2) or options['kernel']!='linear':raise ValueError('unapproved training options')
    dimensions=20 if options['features']=='compact' else 308
    xs=[];ys=[];weights=[];cx=[];cy=[];counts={str(c):0 for c in (-1,0,1,2,3)};small=0
    for record in records:
        labels=np.asarray(record['labels']);features=np.asarray(record['features'])[:,:dimensions]
        if features.shape!=(len(labels),dimensions) or not np.isfinite(features).all() or not np.isin(labels,[-1,0,1,2,3]).all():raise ValueError('invalid training records')
        annotated=np.flatnonzero(np.isin(labels,[0,1,2]));background=np.flatnonzero(labels==3)
        positive=np.isin(labels,[0,2]);rng=np.random.default_rng(42+int(record['group'])*10000+record['frame'])
        background=rng.choice(background,min(len(background),max(20,3*int(positive.sum()))),replace=False)
        selected=np.r_[annotated,background];xs.append(features[selected]);ys.append(positive[selected].astype(int))
        weights.append(np.where(labels[selected]==2,multiplier,1.));small+=int(np.sum(labels[selected]==2))
        cx.append(features[annotated]);cy.append(labels[annotated])
        for c in counts:counts[c]+=int(np.sum(labels[selected]==int(c))) if c!='-1' else int(np.sum(labels==-1))
    x=np.concatenate(xs);y=np.concatenate(ys);weight=np.concatenate(weights)
    if set(y.tolist())!={0,1}:raise ValueError('both binary classes required')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning)
        acceptance=estimator(options).fit(x,y,linearsvc__sample_weight=weight)
        classification=None
        if options.get('classify',True):
            class_x=np.concatenate(cx);class_y=np.concatenate(cy)
            classification=(DummyClassifier(strategy='most_frequent') if len(np.unique(class_y))==1 else estimator(options)).fit(class_x,class_y)
    convergence=[str(w.message) for w in caught if issubclass(w.category,ConvergenceWarning)]
    if convergence:raise ValueError('SVM did not converge: '+str(convergence))
    return dict(schema='small_individuals_v1',family=family,acceptance=acceptance,classification=classification,
                dimensions=dimensions,options=dict(options),groups=sorted({r['group'] for r in records}),counts=counts,
                threshold=0.,nms=float(options.get('nms',.5)),training_target_classes=[0,2],
                label_semantics='native_classes' if classification is not None else 'individual_only',
                weight_audit=dict(multiplier=multiplier,weighted_small=small if multiplier==2 else 0,
                                  small_positive=small,effective_weight_sum=float(weight.sum()),scaler_weighted=False,subtype_weighted=False),
                convergence_warnings=convergence)
