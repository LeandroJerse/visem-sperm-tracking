"""Round-zero execution, frozen controls and auditable saved stages."""
import argparse
import subprocess
import sys
from pathlib import Path
from time import perf_counter
import cv2
import numpy as np
from scripts.pequenos.planos import build_plan, load_references, validate_plan, FAMILIES
from scripts.pequenos.snapshot import create_snapshot
from scripts.pequenos.diagnostico import stage_coverage, case_audit
from scripts.temporais.planos import ROOT, read, save
from scripts.temporais.frames import read_window, clear_cache, file_digest
from scripts.temporais.executar import annotations, stamp
from scripts.temporais.cache_imagens import prepared_image
from algoritmos.temporal.agregacao import window_indices
from scripts.analise.avaliacao_temporal import evaluate_predictions, paired_bootstrap

INDEX=ROOT/'resultados/ciclo_pequenos_20261019.json'


def validate_predictions(plan,predictions):
    expected=[s['id'] for s in plan['samples']]
    if len(set(expected))!=len(expected) or set(predictions)!={c['id'] for c in plan['conditions']}:
        raise ValueError('invalid condition/sample identity')
    for rows in predictions.values():
        ids=[r['id'] for r in rows]
        if len(ids)!=len(expected) or set(ids)!=set(expected):
            raise ValueError('incomplete or duplicate prediction cases')


def finish(batch,plan,predictions,times):
    validate_predictions(plan,predictions)
    from scripts.analise.imagens_temporais import generate_gallery
    from scripts.analise.relatorio_pequenos import report_batch
    trials=[];bootstrap=[]
    for cfg in plan['conditions']:
        rows=predictions[cfg['id']];save(batch/f'predicoes_{cfg["id"]}.json',rows)
        summary=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
        totals={}
        for row in rows:
            for stage,classes in row['stage_coverage'].items():
                target=totals.setdefault(stage,{str(c):dict(annotations=0,covered=0) for c in (0,2)})
                for c,count in classes.items():
                    for name,value in count.items():target[c][name]+=value
        trials.append(dict(id=cfg['id'],condition=cfg,summary=summary,stages=totals,seconds=times[cfg['id']]))
        for participant,s in summary['by_participant'].items():
            bootstrap.append(dict(config_id=cfg['id'],participant=participant,**s['por_grupo']['individuos']))
    save(batch/'resumo.json',dict(trials=trials,bootstrap=paired_bootstrap(bootstrap,'k1'),
        analysis='Round0: controles congelados no desenvolvimento; sem novos ajustes, sem seleção de vencedor, não OOF.'))
    gallery=generate_gallery(batch)
    content=gallery.read_text(encoding='utf-8').replace('Comparações temporais','Pequenos: round0').replace('detecções temporais','detecções: controles do round0')
    gallery.write_text(content,encoding='utf-8')
    report_batch(batch)
    save(batch/'execucao.json',dict(status='computed_pending_visual_audit',fits=0,
        conditions=len(trials),samples=len(plan['samples']),inferences=sum(len(x) for x in predictions.values())))


def execute_plan(plan_path: Path) -> Path:
    plan=read(plan_path);validate_plan(plan)
    family,variant=plan['family'],plan['variant']
    branch=family+('_hibrido' if variant=='hibrido' else '')+'_pequenos'
    batch=ROOT/'resultados/frame-to-frame'/branch/'round0'/stamp()
    batch.mkdir(parents=True,exist_ok=False)
    plan['runtime_snapshot']=create_snapshot(plan['historical_provenance'])
    plan['code']={str(p.relative_to(ROOT)):file_digest(p) for folder in ('scripts/pequenos','scripts/analise','scripts/temporais','algoritmos/temporal') for p in (ROOT/folder).glob('*.py')}
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running',fits=0))
    images={c['id']:[] for c in plan['conditions']};targets={};predictions={};times={}
    try:
        for position,sample in enumerate(plan['samples']):
            maximum=max(c['k'] for c in plan['conditions'])
            frames,local,available=read_window(sample,maximum);lookup=dict(zip(available,frames))
            target=batch/'alvos'/(sample['id'].replace(':','_')+'.png');target.parent.mkdir(exist_ok=True)
            cv2.imencode('.png',frames[local])[1].tofile(target);targets[sample['id']]=target
            for cfg in plan['conditions']:
                indices=window_indices(sample['frame_index'],sample['frame_count'],cfg['k'])
                window=[lookup[i] for i in indices]
                image,_=prepared_image(window,indices.index(sample['frame_index']),cfg,
                    dict(video=sample['video_sha256'],indices=list(indices)))
                path=batch/'entradas'/cfg['id']/target.name;path.parent.mkdir(parents=True,exist_ok=True)
                cv2.imencode('.png',image)[1].tofile(path)
                images[cfg['id']].append(dict(id=sample['id'],path=str(path),sha256=file_digest(path)))
            if position%30==0:print('PREPARE',family,variant,position+1,len(plan['samples']),flush=True)
        for cfg in plan['conditions']:
            cid=cfg['id'];request=dict(snapshot=plan['runtime_snapshot'],family=family,
                environment=plan['historical_provenance']['environment'],
                config=plan['reference']['config'],model=plan['models'].get(cid),images=images[cid])
            req=batch/f'pedido_{cid}.json';out=batch/f'inferencia_{cid}.json';save(req,request)
            start=perf_counter()
            subprocess.run([sys.executable,str(ROOT/'scripts/pequenos/controle_historico.py'),
                            '--request',str(req),'--output',str(out)],check=True,cwd=ROOT)
            times[cid]=perf_counter()-start;rows=read(out)
            if [r['id'] for r in rows]!=[s['id'] for s in plan['samples']]:raise ValueError('worker cases differ')
            for row,sample in zip(rows,plan['samples']):
                truth=annotations(sample)
                row.update(participant=sample['participant'],frame_index=sample['frame_index'],
                           image_path=str(targets[row['id']]),annotations=truth,
                           stage_coverage=stage_coverage(truth,row['stages']))
                row['case_audit']=case_audit(truth,row['stages'],row['boxes'],row['labels'],row['label_semantics'])
            predictions[cid]=rows
            print('INFERRED',family,variant,cid,len(rows),flush=True)
        validate_plan(plan)
        for path,h in plan['code'].items():
            if file_digest(ROOT/path)!=h:raise ValueError('executor sources changed during run')
        finish(batch,plan,predictions,times)
    except Exception as error:
        save(batch/'execucao.json',dict(status='failed',error=repr(error),fits=0))
        raise
    finally:clear_cache()
    return batch


def prepare():
    refs=load_references();plans={}
    for family in FAMILIES:
        for variant in ('classico','hibrido'):
            key=family+'_'+variant;plan=build_plan(0,family,variant,refs)
            path=ROOT/'analise/planos_pequenos_20261019'/f'{key}_round0.json'
            if path.exists() and read(path)!=plan:raise ValueError('existing plan differs')
            save(path,plan);plans[key]=str(path)
    if INDEX.exists():raise ValueError('cycle index already exists; use saved plans')
    save(INDEX,dict(status='prepared',plans=plans,rounds={}))
    return plans


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--run-round0',action='store_true');args=parser.parse_args()
    if args.prepare:print(prepare())
    elif args.run_round0:
        index=read(INDEX)
        for key,path in index['plans'].items():
            if key+'/round0' in index['rounds']:continue
            batch=execute_plan(Path(path));index['rounds'][key+'/round0']=str(batch)
            save(INDEX,index);print('DONE',key,batch,flush=True)
        index['status']='round0_computed_pending_audit';save(INDEX,index)
    else:parser.error('choose --prepare or --run-round0')
