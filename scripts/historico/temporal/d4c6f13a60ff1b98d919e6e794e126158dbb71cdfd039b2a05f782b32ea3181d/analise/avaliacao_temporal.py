"""Temporal experiment adapters to the unchanged grouped matching protocol."""
import numpy as np
from scripts.analise.avaliacao_deteccao import Objeto,avaliar as evaluate_classes
from scripts.analise.avaliacao_individuos import avaliar,agregar


def objects(rows):
    return [Objeto(i,int(r[0]),*map(float,r[1:])) for i,r in enumerate(rows)]


def evaluate_predictions(rows: list[dict], annotations: dict) -> dict:
    evaluations=[];seen=set();class_counts={str(c):dict(tp=0,fp=0,fn=0) for c in (0,1,2)}
    applicable=True
    for row in rows:
        key=row['id']
        if key in seen or key not in annotations:raise ValueError('duplicate prediction or missing annotation')
        seen.add(key)
        if len(row['boxes'])!=len(row['labels']):raise ValueError('box/label length mismatch')
        truth=objects(annotations[key]);predicted=objects([[label,*box] for box,label in zip(row['boxes'],row['labels'])])
        evaluation=avaliar(truth,predicted)
        evaluations.append(dict(id=key,participant=str(row['participant']),evaluation=evaluation))
        if row.get('label_semantics')=='individual_only':applicable=False
        else:
            strict=evaluate_classes(truth,predicted)
            for c in class_counts:
                for name in ('tp','fp','fn'):class_counts[c][name]+=strict['principal']['por_classe'][c][name]
    if not evaluations:raise ValueError('empty prediction set')
    if seen!=set(annotations):raise ValueError('prediction/annotation sample sets differ')
    for counts in class_counts.values():
        denom=2*counts['tp']+counts['fp']+counts['fn']
        counts['f1']=2*counts['tp']/denom if denom else None
    aggregate=agregar([r['evaluation'] for r in evaluations])
    participants={g:agregar([r['evaluation'] for r in evaluations if r['participant']==g]) for g in sorted({r['participant'] for r in evaluations})}
    if not applicable:
        aggregate['classificacao_individuos']=None
        for value in participants.values():value['classificacao_individuos']=None
    return dict(aggregate=aggregate,by_participant=participants,
                per_class=class_counts if applicable else None,classification_applicable=applicable)


def f1(summary):
    value=summary['aggregate']['por_grupo']['individuos']['f1']
    return value if value is not None else -1.


def paired_bootstrap(rows: list[dict], control_id: str, seed: int=42) -> dict:
    table={}
    for row in rows:
        key=(row['config_id'],str(row['participant']))
        table.setdefault(key,np.zeros(3))
        table[key]+=np.array([row[x] for x in ('tp','fp','fn')])
    groups=sorted(g for c,g in table if c==control_id)
    if not groups:raise ValueError('missing bootstrap control')
    rng=np.random.default_rng(seed);draw=rng.integers(0,len(groups),(2000,len(groups)))
    def scores(cid):
        if {g for c,g in table if c==cid}!=set(groups):raise ValueError('unpaired participant sets')
        counts=np.stack([table[cid,g] for g in groups])[draw].sum(axis=1)
        denominator=2*counts[:,0]+counts[:,1]+counts[:,2]
        return np.divide(2*counts[:,0],denominator,out=np.full(2000,np.nan),where=denominator>0)
    base=scores(control_id);result={}
    for cid in sorted({c for c,g in table}):
        delta=scores(cid)-base;valid=delta[np.isfinite(delta)]
        result[cid]=dict(interval_95=np.quantile(valid,[.025,.975]).tolist() if len(valid) else None,
                         participants=len(groups),replicates=2000,seed=seed,valid_replicates=len(valid),exploratory=True)
    return result
