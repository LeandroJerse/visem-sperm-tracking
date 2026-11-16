"""Strict round-zero plans built from frozen historical references."""
from copy import deepcopy
from pathlib import Path
from scripts.temporais.planos import ROOT, read, save
from scripts.temporais.frames import file_digest
from algoritmos.temporal.agregacao import validate_config

TRAIN_GROUPS={'11','15','19','21','22','23','35','36','60'}
FAMILIES=('limiarizacao','blobs','watershed')


def validate_plan(plan: dict, verify_files: bool=True) -> None:
    if plan.get('cycle_id')!='pequenos_20261019' or plan.get('round')!=0:
        raise ValueError('only approved round0 is implemented')
    family=plan.get('family');variant=plan.get('variant')
    if family not in FAMILIES or variant not in ('classico','hibrido'):
        raise ValueError('invalid family or variant')
    if plan.get('reference',{}).get('family')!=family:
        raise ValueError('reference family mismatch')
    conditions=plan.get('conditions',[]);samples=plan.get('samples',[])
    if not 1<=len(conditions)<=2 or not 1<=len(samples)<=133:
        raise ValueError('round0 budget exceeded')
    if len({c['id'] for c in conditions})!=len(conditions):
        raise ValueError('duplicate condition')
    if len({s['id'] for s in samples})!=len(samples):
        raise ValueError('duplicate sample')
    for c in conditions:
        if not {'id','k','method','family','variant','reference_id'}<=c.keys():
            raise ValueError('incomplete effective configuration')
        if c['family']!=family or c['variant']!=variant:
            raise ValueError('mixed family')
        validate_config(c)
    for s in samples:
        if str(s['participant']) not in TRAIN_GROUPS or s['split']!='train':
            raise ValueError('reserved participant in development')
        if s['id']!=f"{s['participant']}:{s['frame_index']}":
            raise ValueError('sample identity mismatch')
    if verify_files:
        for path,digest in plan.get('sources',{}).items():
            if file_digest(path)!=digest: raise ValueError('source hash mismatch')
        if not plan.get('sources'): raise ValueError('missing source provenance')
        entry=load_references()[family+'_'+variant]
        expected=build_plan(0,family,variant,{family+'_'+variant:entry},verify_files=False)
        for name in ('reference','conditions','samples','models','frozen_winner','sources',
                     'historical_provenance','evaluation_scope','budget','criterion','seed'):
            if plan.get(name)!=expected[name]:raise ValueError('frozen binding changed: '+name)
        if variant=='hibrido' and set(plan['models'])!={c['id'] for c in conditions}:
            raise ValueError('missing hybrid model')
        path='algoritmos/temporal/agregacao.py'
        if file_digest(ROOT/path)!=plan['historical_provenance']['hashes'][path]:
            raise ValueError('historical aggregation changed')
        checked=set()
        for s in samples:
            for kind in ('video','annotation'):
                identity=(s[kind+'_path'],s[kind+'_sha256'])
                if identity not in checked:
                    if file_digest(identity[0])!=identity[1]: raise ValueError('data changed')
                    checked.add(identity)
        for item in plan.get('models',{}).values():
            if file_digest(item['model_file'])!=item['model_sha256']:
                raise ValueError('model changed')
        if len(samples)!=133 or {str(s['participant']) for s in samples}!=TRAIN_GROUPS:
            raise ValueError('incomplete approved development inventory')


def build_plan(round_number: int, family: str, variant: str,
               references: dict, previous: dict | None=None, verify_files: bool=True) -> dict:
    if round_number!=0: raise ValueError('later rounds require their implementation and analysis')
    entry=references[family+'_'+variant]
    frozen=entry['freeze'];wanted={'k1',frozen['winner']}
    conditions=[dict(c,role='spatial_control_and_frozen' if len(wanted)==1 else
                     ('spatial_control' if c['id']=='k1' else 'frozen_reference'))
                for c in frozen['conditions'] if c['id'] in wanted]
    plan=dict(schema_version=1,cycle_id='pequenos_20261019',round=0,family=family,
              variant=variant,reference=deepcopy(frozen['references']['native_reference']),
              conditions=conditions,samples=deepcopy(entry['samples']),
              models={k:deepcopy(v) for k,v in frozen['references'].items() if k in wanted},
              frozen_winner=frozen['winner'],sources=entry['sources'],
              historical_provenance=entry['provenance'],
              evaluation_scope='development_frozen_full_fit_diagnostic_NOT_OOF',
              budget=dict(max_conditions=2,max_samples=133,max_fits=0),
              criterion='grouped_individuals_0_2_iou_0.5',seed=42,
              hypothesis='Reproduce controls and locate stage losses before changing proposals.')
    validate_plan(plan,verify_files=verify_files)
    return plan


def load_references() -> dict:
    index_path=ROOT/'resultados/ciclo_temporal_20261018.json';index=read(index_path)
    references={}
    for family in FAMILIES:
        for variant in ('classico','hibrido'):
            key=family+'_'+variant
            final_path=Path(index['panels'][key+'/final'])/'plano.json'
            sample_path=Path(index['rounds'][key+'/round1'])/'plano.json'
            final=read(final_path);source=read(sample_path)
            references[key]=dict(freeze=final['freeze'],samples=source['samples'],
                provenance=final['provenance'],sources={str(p):file_digest(p)
                    for p in (index_path,final_path,sample_path)})
    return references
