"""Deterministic temporal grids and selection-based historical references."""
import csv
from copy import deepcopy
import json
from pathlib import Path
from scripts.temporais.frames import file_digest
from scripts.temporais.limiarizacao import config_digest
from scripts.analise.avaliacao_temporal import evaluate_predictions,f1

ROOT=Path(__file__).resolve().parents[2]
BATCHES={'limiarizacao':'20261005T203812339611Z','blobs':'20261006T173239653966Z','watershed':'20261018T132347371907Z'}


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def entry_rank(candidate,conditions):
    cid=candidate.get('cid',candidate.get('id'));sizes={c['id']:c['k'] for c in conditions}
    k=sizes[cid]
    return (-candidate['f1'],k!=1,k,cid,candidate.get('C',0),abs(candidate.get('threshold',0)),candidate.get('threshold',0))


def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    temporary.replace(path)


def build_round_plan(round_number: int, family: str, variant: str, references: dict, previous: dict) -> dict:
    if round_number not in range(6) or family not in BATCHES or variant not in ('classico','hibrido'):raise ValueError('invalid round identity')
    if references['family']!=family or references['variant']!=variant:raise ValueError('reference identity mismatch')
    conditions=[dict(k=1,method='mean')]
    if round_number==1:conditions += [dict(k=k,method=m) for m in ('mean','median','extreme') for k in (3,4,5,7,9)]
    elif round_number==2:
        conditions += [dict(k=k,method=m) for m in ('aligned_mean','aligned_median') for k in (3,4,5,7,9)]
        conditions += previous.get('shortlist',[])[:1]
    elif round_number==3:
        conditions += [dict(k=k,method='nlm') for k in (3,5,7,9)]
        conditions += previous.get('shortlist',[])[:2]
    elif round_number in (4,5):conditions+=previous.get('shortlist',[])[:2]
    unique={}
    for condition in conditions:
        cfg={k:v for k,v in condition.items() if k in ('k','method','polarity','flow','nlm')}
        cfg.update(family=family,variant=variant,reference_id=references['id'])
        cfg.setdefault('polarity','bright')
        cid='k1' if cfg['k']==1 else f'{cfg["method"]}_k{cfg["k"]}'
        unique[cid]=dict(id=cid,**cfg)
    maximum={0:1,1:16,2:12,3:7,4:3,5:3}[round_number]
    if len(unique)>maximum:raise ValueError('condition budget exceeded')
    return dict(schema_version=1,round=round_number,family=family,variant=variant,reference=deepcopy(references),
                conditions=list(unique.values()),criterion='grouped_individuals_0_2_iou_0.50',
                evaluation_scope='apparent_development' if round_number<4 else 'grouped_cv',seed=42)


def _csv_rows(directory,filename):
    direct=directory/filename
    paths=[direct] if direct.exists() else sorted(directory.rglob(filename))
    if not paths:raise ValueError(f'missing saved boxes: {directory}')
    collected={};hashes={}
    for path in paths:
        hashes[str(path.relative_to(ROOT))]=file_digest(path)
        with path.open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                key=f'{row["video_id"]}:{int(row["quadro"])}'
                collected.setdefault(key,[]).append([int(row['classe']),*[float(row[x]) for x in ('caixa_x_px','caixa_y_px','caixa_largura_px','caixa_altura_px')]])
    return collected,hashes


def freeze_references(inventory: dict, saved_predictions: dict | None=None) -> dict:
    """Re-match finite archived finalist pools on exactly the same 60 images."""
    samples=[s for s in inventory['samples'] if s['split']=='selection']
    expected={s['id'] for s in samples};result={}
    for family in BATCHES:
        classic_plan=read(ROOT/f'scripts/{family}/videos/plano_final.json')
        base=ROOT/f'resultados/frame-to-frame/{family}/selecao'
        batches=sorted(base.glob('batch__*'))
        if len(batches)!=1:raise ValueError('ambiguous historical selection batch')
        execution=read(batches[0]/'execucao.json');locations={r['configuracao_id']:ROOT/r['pasta'] for r in execution['execucoes']}
        trials=[]
        common_truth=None
        for item in classic_plan['configuracoes']:
            truth,h1=_csv_rows(locations[item['id']],'anotacoes.csv');detections,h2=_csv_rows(locations[item['id']],'deteccoes.csv')
            if set(truth)!=expected or set(detections)-expected:raise ValueError('historical sample mismatch')
            if common_truth is not None and truth!=common_truth:raise ValueError('different annotations between controls')
            common_truth=truth
            rows=[dict(id=k,participant=k.split(':')[0],boxes=[r[1:] for r in detections.get(k,[])],labels=[r[0] for r in detections.get(k,[])]) for k in sorted(expected)]
            cfg=dict(family=family,classic=item)
            reference=dict(id=f'{family}/classic/{item["id"]}',family=family,variant='classico',loader='native_classic',config=cfg,config_sha256=config_digest(cfg))
            trials.append(dict(reference=reference,summary=evaluate_predictions(rows,truth),sources={**h1,**h2}))
        champion=max(trials,key=lambda r:(f1(r['summary']),r['reference']['id']))
        result[family+'_classico']=dict(reference=champion['reference'],trials=trials)
        directory=ROOT/f'resultados/frame-to-frame/{family}_hibrido/selecao/batch__{BATCHES[family]}'
        frozen=read(directory/'congelamento.json');trials=[]
        for item in frozen['models']:
            path=directory/f'predicoes_{item["id"]}.json';old=read(path)
            if {f'{r["video_id"]}:{r["frame"]}' for r in old}!=expected:raise ValueError('hybrid sample mismatch')
            rows=[dict(r,id=f'{r["video_id"]}:{r["frame"]}',participant=str(r['video_id'])) for r in old]
            truth={r['id']:r['annotations'] for r in rows}
            for key in expected:
                import numpy as np
                if not np.allclose(truth[key],common_truth[key],atol=1e-5,rtol=0):raise ValueError('classical/hybrid annotation mismatch')
            model=ROOT/item['model'];meta=read(model/'model.json')
            if file_digest(model/'model.joblib')!=item['sha256']:raise ValueError('frozen model changed')
            kind=item.get('condition',{}).get('kind','native')
            loader=f'algoritmos.hibridos.{family}'
            if family=='blobs':loader+='_' + ('recuperacao' if kind=='control' else 'classe0')
            if family=='watershed' and kind!='control':loader+='_classe0'
            if loader.endswith('_classe0'):
                for r in rows:r['label_semantics']='individual_only'
            ref=dict(id=f'{family}/hybrid/{BATCHES[family]}/{item["id"]}',family=family,variant='hibrido',loader=loader,
                     config=meta['config'],config_sha256=config_digest(meta['config']),model_path=str(model),model_sha256=meta['sha256'],metadata_sha256=file_digest(model/'model.json'))
            trials.append(dict(reference=ref,summary=evaluate_predictions(rows,truth),sources={str(path.relative_to(ROOT)):file_digest(path)}))
        champion=max(trials,key=lambda r:(f1(r['summary']),r['reference']['id']))
        result[family+'_hibrido']=dict(reference=champion['reference'],trials=trials)
    return result
