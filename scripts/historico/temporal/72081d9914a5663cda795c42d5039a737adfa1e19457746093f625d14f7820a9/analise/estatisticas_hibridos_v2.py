"""Paired participant sensitivity; no frame-level pseudo-replication."""
import numpy as np


def score(counts):
    tp,fp,fn=np.asarray(counts).sum(axis=0)
    denominator=2*tp+fp+fn
    return float(2*tp/denominator) if denominator else 0.


def paired_difference(candidate, baseline):
    if set(candidate)!=set(baseline) or len(candidate)<2:
        raise ValueError('same independent participants required')
    groups=sorted(candidate)
    a=np.array([[candidate[g][k] for k in ('tp','fp','fn')] for g in groups])
    b=np.array([[baseline[g][k] for k in ('tp','fp','fn')] for g in groups])
    rng=np.random.default_rng(42)
    indices=rng.integers(0,len(groups),size=(3000,len(groups)))
    differences=[score(a[i])-score(b[i]) for i in indices]
    return {'participants':groups,'difference':score(a)-score(b),
            'interval_95':np.quantile(differences,[.025,.975]).tolist(),
            'leave_one_out':{g:score(np.delete(a,i,axis=0))-score(np.delete(b,i,axis=0)) for i,g in enumerate(groups)},
            'resamples':3000,'seed':42,
            'scope':'Exploratório: poucos participantes, dados de desenvolvimento já consultados e seleção múltipla; não comprova superioridade estatística.'}
