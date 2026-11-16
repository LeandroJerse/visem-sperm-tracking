"""Explicit temporal rounds: frozen plan, saved predictions, mandatory artifacts."""
import argparse,importlib
from datetime import datetime,timezone
from pathlib import Path
from time import perf_counter
import cv2,numpy as np
from scripts.temporais.planos import ROOT,read,save,build_round_plan
from scripts.temporais.frames import read_window,clear_cache,file_digest
from scripts.temporais.inventario import read_annotations
from algoritmos.temporal.agregacao import aggregate,validate_config,window_indices
from scripts.analise.avaliacao_temporal import evaluate_predictions,f1,paired_bootstrap
from scripts.temporais.cache_imagens import prepared_image,predict_prepared


def stamp():return 'batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def preflight(plan: dict) -> dict:
    number=plan.get('round');limits={0:1,1:16,2:12,3:7,4:3,5:3}
    if number not in limits or not 1<=len(plan.get('conditions',[]))<=limits[number]:raise ValueError('invalid round or budget')
    if plan.get('family') not in ('limiarizacao','blobs','watershed') or plan.get('variant') not in ('classico','hibrido'):raise ValueError('invalid family')
    ids=set()
    for cfg in plan['conditions']:
        validate_config(cfg)
        if cfg['id'] in ids or cfg['family']!=plan['family'] or cfg['variant']!=plan['variant'] or cfg['reference_id']!=plan['reference']['id']:raise ValueError('condition identity mismatch')
        ids.add(cfg['id'])
    for path,expected in plan.get('sources',{}).items():
        if file_digest(path)!=expected:raise ValueError('source changed')
    return dict(conditions=len(ids),samples=len(plan.get('samples',[])),inferences=len(ids)*len(plan.get('samples',[])))


def annotations(sample):
    rows=read_annotations(Path(sample['annotation_path']));w,h=sample['width'],sample['height']
    return [[c,(x-bw/2)*w,(y-bh/2)*h,bw*w,bh*h] for c,x,y,bw,bh in rows]


def finish(batch,plan,predictions,timings):
    expected=[r['id'] for r in plan['samples']]
    conditions=[c['id'] for c in plan['conditions']]
    if len(set(expected))!=len(expected) or len(set(conditions))!=len(conditions) or set(predictions)!=set(conditions):raise ValueError('invalid planned sample/condition identity')
    for rows in predictions.values():
        actual=[r['id'] for r in rows]
        if len(actual)!=len(expected) or set(actual)!=set(expected):raise ValueError('incomplete or duplicated prediction cases')
    from scripts.analise.imagens_temporais import generate_gallery
    from scripts.analise.relatorio_temporal import generate_report
    trials=[];bootstrap=[]
    for cfg in plan['conditions']:
        rows=predictions[cfg['id']];save(batch/f'predicoes_{cfg["id"]}.json',rows)
        summary=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
        trials.append(dict(id=cfg['id'],condition=cfg,summary=summary,seconds=timings.get(cfg['id'],0)))
        for group,s in summary['by_participant'].items():bootstrap.append(dict(config_id=cfg['id'],participant=group,**s['por_grupo']['individuos']))
    ranking=sorted(trials,key=lambda t:(-f1(t['summary']),t['condition']['k'],t['id']))
    control=next((r for r in trials if r['id']=='k1'),trials[0]);leader=ranking[0]
    cm=control['summary']['aggregate']['por_grupo']['individuos'];lm=leader['summary']['aggregate']['por_grupo']['individuos']
    analysis=f"Melhor nesta amostra: {leader['id']}; F1 {cm['f1']} -> {lm['f1']}; delta TP {lm['tp']-cm['tp']:+d}, FP {lm['fp']-cm['fp']:+d}, FN {lm['fn']-cm['fn']:+d}."
    summary=dict(trials=trials,shortlist=[r['condition'] for r in ranking if r['condition']['k']!=1][:2],analysis=analysis,
                 bootstrap=paired_bootstrap(bootstrap,control['id']))
    save(batch/'resumo.json',summary)
    generate_gallery(batch);generate_report(batch)
    save(batch/'execucao.json',dict(status='computed_artifacts_pending_visual_review',samples=len(plan['samples']),conditions=len(trials),inferences=sum(map(len,predictions.values()))))
    return summary


def run_round(plan: dict) -> Path:
    preflight(plan)
    if plan['round']>3:raise ValueError('training rounds use their dedicated executor')
    family,variant=plan['family'],plan['variant'];module=importlib.import_module('scripts.temporais.'+family)
    ref=module.load_reference(plan['reference'])
    branch=family+('_hibrido' if variant=='hibrido' else '')+'_temporal'
    batch=ROOT/'resultados/frame-to-frame'/branch/f'round{plan["round"]}'/stamp();batch.mkdir(parents=True,exist_ok=False)
    from scripts.temporais.proveniencia import snapshot
    plan={**plan,'provenance':snapshot()}
    plan={**plan,'code':{str(p.relative_to(ROOT)):file_digest(p) for folder in ['algoritmos/temporal','scripts/temporais'] for p in (ROOT/folder).glob('*.py')}}
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
    predictions={c['id']:[] for c in plan['conditions']};timings={c['id']:0. for c in plan['conditions']}
    targets=batch/'alvos';targets.mkdir()
    try:
        for index,sample in enumerate(plan['samples']):
            truth=annotations(sample)
            largest=max(c['k'] for c in plan['conditions'])
            window,_,available=read_window(sample,largest)
            lookup=dict(zip(available,window))
            for cfg in plan['conditions']:
                indices=window_indices(sample['frame_index'],sample['frame_count'],cfg['k'])
                frames=[lookup[i] for i in indices];target=indices.index(sample['frame_index'])
                path=targets/(sample['id'].replace(':','_')+'.png')
                if not path.exists() and not cv2.imwrite(str(path),frames[target]):raise ValueError('target write failed')
                start=perf_counter()
                image,cache=prepared_image(frames,target,cfg,dict(video=sample['video_sha256'],indices=list(indices)))
                result=predict_prepared(module,image,ref,cfg);timings[cfg['id']]+=perf_counter()-start
                predictions[cfg['id']].append(dict(id=sample['id'],participant=sample['participant'],frame_index=sample['frame_index'],image_path=str(path),annotations=truth,
                        boxes=result['boxes'].tolist(),labels=result['labels'].tolist(),scores=None if result['scores'] is None else result['scores'].tolist(),
                        label_semantics=result['label_semantics'],source_indices=list(indices),target_index=target,prepared_cache=cache))
            if index%20==0:print(f"ROUND {family}/{variant}/{plan['round']} {index+1}/{len(plan['samples'])}",flush=True)
        finish(batch,plan,predictions,timings)
    except Exception as error:
        for cid,rows in predictions.items():save(batch/f'parcial_{cid}.json',rows)
        save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
    finally:clear_cache()
    return batch


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan',type=Path,required=True)
    mode=parser.add_mutually_exclusive_group(required=True);mode.add_argument('--preflight',action='store_true');mode.add_argument('--run',action='store_true')
    args=parser.parse_args();plan=read(args.plan)
    print(preflight(plan) if args.preflight else str(run_round(plan)))
