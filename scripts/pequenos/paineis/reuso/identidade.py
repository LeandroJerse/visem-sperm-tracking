"""Prove a native classic condition is exactly the historical reference."""
from algoritmos.temporal.agregacao import validate_config
from scripts.temporais.planos import ROOT,read
from scripts.temporais.frames import file_digest


def identical_conditions(plan):
    if plan['variant']!='classico':
        return []
    anchor=validate_config(next(c for c in plan['conditions'] if c['id']=='frozen'))
    output=[]
    for condition in plan['conditions']:
        if condition['id']=='frozen' or condition.get('profile') is not None or condition.get('box_scale')!=1:
            continue
        effective=validate_config(condition)
        if all(effective[k]==anchor[k] for k in ('k','method','polarity','flow','nlm')):
            output.append(condition['id'])
    return output


def certify(plan,origin):
    aliases=identical_conditions(plan)
    if not aliases:
        raise ValueError('no identical classical condition')
    previous=read(origin['plan'])
    if previous['reference']!=plan['reference']:
        raise ValueError('native detector parameters changed')
    hashes={name:digest for name,digest in previous['provenance']['hashes'].items()
            if name.startswith(('algoritmos/classicos/','algoritmos/temporal/'))
            or name=='algoritmos/hibridos/comum.py'}
    required={'algoritmos/temporal/agregacao.py','algoritmos/classicos/temporal.py',
              'algoritmos/hibridos/comum.py'}
    if not required<=set(hashes):
        raise ValueError('incomplete historical source evidence')
    for name,digest in hashes.items():
        if file_digest(ROOT/name)!=digest:
            raise ValueError('historical native source changed: '+name)
    return dict(aliases={cid:'frozen' for cid in aliases},source_hashes=hashes,
                reason='Same native detector, effective temporal parameters, no proposal or box changes.',
                mode='identical_condition_replay',new_inference=False)
