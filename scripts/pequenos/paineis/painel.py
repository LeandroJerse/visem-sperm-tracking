"""Post-development panels; immutable models, previous anchor and explicit freeze."""
import argparse,copy,importlib,html
from pathlib import Path
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor,as_completed
import cv2,numpy as np
from threadpoolctl import threadpool_limits
from algoritmos.temporal.agregacao import aggregate,window_indices,validate_config
from algoritmos.hibridos.comum import classic_result
from algoritmos.classicos.pequenos import generate_proposals,merge_proposals,recover_boxes
from scripts.pequenos.registros import classic_labels,classic_output
from scripts.pequenos.planos import TRAIN_GROUPS
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest,read_window,clear_cache,probe_video
from scripts.temporais.executar import annotations,stamp
from scripts.temporais.videos import stream_windows,PlayableWriter
from scripts.analise.imagens_temporais import comparison,generate_gallery
from scripts.analise.avaliacao_temporal import evaluate_predictions,paired_bootstrap

INDEX=ROOT/'resultados/paineis_pequenos_20261020.json'
INVENTORY=ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json'


def score(row):
    value=row['summary']['aggregate']['por_grupo']['individuos']['f1']
    return -1. if value is None else value


def choose_candidate(rows,phase):
    if phase!='selection_images':raise ValueError('candidate choice requires selection images')
    if not {'k1','frozen'}<={r['id'] for r in rows}:raise ValueError('both controls required')
    candidates=[r for r in rows if r['id'] not in ('k1','frozen')]
    return min(candidates,key=lambda r:(-score(r),r['condition']['k'],r['id']))['id'] if candidates else None


def freeze(rows,phase):
    if phase!='selection':raise ValueError('freeze requires selection videos')
    controls={r['id']:r for r in rows if r['id'] in ('k1','frozen')}
    if set(controls)!={'k1','frozen'}:raise ValueError('both controls required')
    candidates=[r for r in rows if r['id'] not in controls]
    if len(candidates)>1:raise ValueError('only one video candidate')
    promoted=bool(candidates and score(candidates[0])>max(map(score,controls.values())))
    return dict(winner=candidates[0]['id'] if promoted else 'frozen',promoted=promoted,
                criterion='F1 grouped 0/2 strictly above both controls; tie preserves frozen',
                no_further_tuning=True)


def validate_replay(rows,truth):
    if len(rows)!=len(truth) or {r['id'] for r in rows}!=set(truth):raise ValueError('replay identities differ')
    if any(r['annotations']!=truth[r['id']] for r in rows):raise ValueError('replay annotations differ')


def sources():
    folders=('algoritmos/classicos','algoritmos/hibridos','algoritmos/temporal',
             'scripts/pequenos','scripts/temporais','scripts/analise',
             'scripts/pequenos/paineis','scripts/analise/revisoes')
    return {p.relative_to(ROOT).as_posix():file_digest(p) for folder in folders for p in (ROOT/folder).glob('*.py')}


def verify_files(items):
    for path,digest in items.items():
        if file_digest(path)!=digest:raise ValueError('source changed: '+str(path))


def build_plans():
    index=read(ROOT/'resultados/ciclo_pequenos_20261019.json')
    if index['status']!='round5_complete_audited':raise ValueError('rounds not audited')
    plans={}
    for key,base_path in index['plans'].items():
        base=read(base_path);r4=Path(index['rounds'][key+'/round4']);r5=Path(index['rounds'][key+'/round5'])
        previous=read(r4/'plano.json');shortlist=read(r5/'plano.json')['conditions']
        frozen=next(c for c in base['conditions'] if c['id']==base['frozen_winner'])
        conditions=[dict(frozen,id='frozen',role='historical_frozen_reference',original_id=frozen['id'])]+copy.deepcopy(shortlist)
        models={}
        if base['variant']=='hibrido':
            trained=read(r4/'treinamento.json')['results']
            models={c['id']:dict(model_file=trained[c['id']]['model_path'],model_sha256=trained[c['id']]['model_sha256']) for c in shortlist}
        source_paths=[Path(base_path),r4/'plano.json',r4/'resumo.json',r5/'plano.json',
                      ROOT/'analise/plano_pequenos_20261019.md',INVENTORY]
        if models:source_paths.append(r4/'treinamento.json')
        plans[key]=dict(key=key,cycle_id='pequenos_20261019',round=5,family=base['family'],
                       variant=base['variant'],reference=base['reference'],base=base,
                       conditions=conditions,models=models,code=sources(),
                       sources={str(p):file_digest(p) for p in source_paths},
                       policy='selection_images_then_videos_then_freeze_then_final',
                       training_groups=sorted(TRAIN_GROUPS),new_fits=0)
    return plans


class Predictor:
    def __init__(self,plan):
        self.plan=plan;self.models={}
        if plan['variant']=='hibrido':
            self.module=importlib.import_module('algoritmos.hibridos.'+plan['family'])
            for cid,spec in plan['models'].items():
                if file_digest(spec['model_file'])!=spec['model_sha256']:raise ValueError('model changed')
                model=self.module.load_model(spec['model_file'])
                condition=next(c for c in plan['conditions'] if c['id']==cid)
                if set(model['groups'])!=TRAIN_GROUPS or model['condition']!=condition:raise ValueError('model/condition mismatch')
                self.models[cid]=model

    def __call__(self,frames,target,condition):
        image,_=aggregate(frames,target,condition)
        if self.models:
            model=self.models[condition['id']]
            boxes,labels,scores=self.module.predict(image,model)
            return boxes,labels,scores,model['label_semantics']
        family=self.plan['family'];reference=self.plan['reference']
        native=classic_result(image,reference['config'],family)
        legacy=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in native.deteccoes],float).reshape(-1,4)
        profile=condition['profile'];scale=condition['box_scale']
        if profile is None and scale==1:
            return legacy,np.array([d.classe for d in native.deteccoes],int),None,'native_classes'
        extra=generate_proposals(image,family,profile) if profile else dict(boxes=np.empty((0,4)),areas=[])
        boxes=merge_proposals(legacy,extra['boxes']) if profile else legacy.copy()
        count=len(merge_proposals(legacy,[])) if profile else len(legacy)
        areas={tuple(b):float(getattr(d.medidas,'area_estimada_blob',getattr(d.medidas,'area_pixels',0))) for b,d in zip(legacy,native.deteccoes)}
        for b,a in zip(extra['boxes'],extra['areas']):areas.setdefault(tuple(b),float(a))
        labels=classic_labels(np.array([areas[tuple(b)] for b in boxes])*scale**2,reference)
        boxes=recover_boxes(boxes,image.shape[:2],scale);boxes,labels=classic_output(boxes,labels,count)
        return boxes,labels,None,'native_classes'


def validate_replay_inputs(previous,items,phase):
    image=phase=='selection_images';field='samples' if image else 'videos'
    identity='id' if image else 'participant'
    before={r[identity]:r for r in previous[field]};current={r[identity]:r for r in items}
    if len(before)!=len(previous[field]) or len(current)!=len(items) or set(before)!=set(current):raise ValueError('replay input identities differ')
    fields=['participant','split','video_path','video_sha256','width','height','fps','frame_count']
    fields+=['frame_index','annotation_path','annotation_sha256'] if image else ['annotations']
    for key in before:
        if any(before[key][f]!=current[key][f] for f in fields):raise ValueError('replay pixels or indices differ')


def replay(plan,phase,truth,items):
    old=read(ROOT/'resultados/ciclo_temporal_20261018.json')
    batch=Path(old['panels'][plan['key']+'/'+phase]);previous=read(batch/'plano.json')
    validate_replay_inputs(previous,items,phase)
    cid=plan['base']['frozen_winner'];condition=next(c for c in previous['conditions'] if c['id']==cid)
    base_condition=next(c for c in plan['base']['conditions'] if c['id']==cid)
    # Roles are reporting metadata; effective temporal parameters must agree.
    for name in ('k','method','polarity','flow','nlm'):
        if validate_config(condition)[name]!=validate_config(base_condition)[name]:raise ValueError('anchor temporal settings changed')
    if previous['reference']!=plan['reference']:raise ValueError('anchor reference mismatch')
    if plan['variant']=='hibrido':
        if previous['models'][cid]!=plan['base']['models'][cid]:raise ValueError('anchor model identity mismatch')
        spec=previous['models'][cid]
        if file_digest(spec['model_file'])!=spec['model_sha256']:raise ValueError('anchor model modified')
    path=batch/f'predicoes_{cid}.json';rows=read(path);validate_replay(rows,truth)
    summary=next(t['summary'] for t in read(batch/'resumo.json')['trials'] if t['id']==cid)
    if evaluate_predictions(rows,truth)!=summary:raise ValueError('anchor stored metrics disagree')
    return {r['id']:r for r in rows},dict(path=str(path),sha256=file_digest(path),plan=str(batch/'plano.json'),
                                        plan_sha256=file_digest(batch/'plano.json'),mode='saved_prediction_replay')


def validate_inputs(plan,items,phase):
    verify_files(plan['sources']);verify_files({ROOT/p:h for p,h in plan['code'].items()})
    if phase not in ('selection_images','selection','final'):raise ValueError('unknown phase')
    split='selection' if phase=='selection_images' else phase
    groups={'13','29','52','54'} if split=='selection' else {'14','24','38','82'}
    if {str(s['participant']) for s in items}!=groups or any(s['split']!=split for s in items):raise ValueError('partition mismatch')
    if len(plan['conditions'])>(5 if phase=='selection_images' else 3):raise ValueError('condition budget')
    if phase=='final':
        locked=plan.get('freeze',{})
        if locked.get('conditions')!=plan['conditions'] or locked.get('models')!=plan['models'] or locked.get('reference')!=plan['reference']:raise ValueError('frozen contract mismatch')
    checked=set();truth={}
    for item in items:
        path=item['video_path']
        if path not in checked:
            if file_digest(path)!=item['video_sha256']:raise ValueError('video changed')
            checked.add(path)
        if phase=='selection_images':
            if file_digest(item['annotation_path'])!=item['annotation_sha256']:raise ValueError('annotation changed')
            truth[item['id']]=annotations(item)
        else:
            meta=probe_video(path)
            if [a['frame_index'] for a in item['annotations']]!=list(range(meta['frame_count'])):raise ValueError('incomplete annotations')
            for ann in item['annotations']:
                if file_digest(ann['path'])!=ann['sha256']:raise ValueError('annotation changed')
                truth[f'{item["participant"]}:{ann["frame_index"]}']=annotations(dict(meta,annotation_path=ann['path']))
    if len(truth)!=(60 if phase=='selection_images' else 5850 if phase=='selection' else 5910):raise ValueError('sample budget mismatch')
    return truth


def finish(batch,plan,predictions,timings):
    from scripts.analise.revisoes.relatorio_paineis_pequenos import report
    trials=[];boot=[]
    for cfg in plan['conditions']:
        rows=predictions[cfg['id']]
        if len(rows)!=len(plan['samples']) or {r['id'] for r in rows}!={r['id'] for r in plan['samples']}:raise ValueError('incomplete panel')
        save(batch/f'predicoes_{cfg["id"]}.json',rows)
        summary=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
        trials.append(dict(id=cfg['id'],condition=cfg,summary=summary,seconds=timings[cfg['id']]))
        for g,s in summary['by_participant'].items():boot.append(dict(config_id=cfg['id'],participant=g,**s['por_grupo']['individuos']))
    result=dict(trials=trials,bootstrap=paired_bootstrap(boot,'frozen'),new_fits=0,scope=plan['evaluation_scope'])
    save(batch/'resumo.json',result);generate_gallery(batch);report(batch)
    save(batch/'execucao.json',dict(status='computed_pending_audit',samples=len(plan['samples']),conditions=len(trials),new_fits=0))


def run_panel(plan,items,phase):
    cv2.setNumThreads(2)
    with threadpool_limits(limits=1):return _run_panel(plan,items,phase)


def _run_panel(plan,items,phase):
    truth=validate_inputs(plan,items,phase);anchor,origin=replay(plan,phase,truth,items)
    branch=plan['family']+('_hibrido' if plan['variant']=='hibrido' else '')+'_pequenos'
    directory=ROOT/'resultados'/('frame-to-frame' if phase=='selection_images' else 'videos')/branch/('selecao_imagens' if phase=='selection_images' else 'selecao' if phase=='selection' else 'final')
    batch=directory/stamp();batch.mkdir(parents=True)
    plan=dict(plan,phase=phase,samples=[dict(id=i) for i in truth],items=items,
              evaluation_scope=phase+'_historically_exposed',anchor_replay=origin)
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
    for path,digest in plan['code'].items():
        prefix='algoritmos/hibridos/historico/paineis_pequenos' if path.startswith('algoritmos/') else 'scripts/historico/paineis_pequenos'
        target=ROOT/prefix/digest/path;target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():target.write_bytes((ROOT/path).read_bytes())
        if file_digest(target)!=digest:raise ValueError('archive mismatch')
    runtime=Predictor(plan);predictions={c['id']:[] for c in plan['conditions']};timings={c['id']:0. for c in plan['conditions']};timings['frozen']=None
    maximum=max(c['k'] for c in plan['conditions'] if c['id']!='frozen')
    targets=batch/'alvos';targets.mkdir();media=[]

    def process(participant,frame,frames,local,indices,count,visual,writers=None):
        identifier=f'{participant}:{frame}';path=targets/(identifier.replace(':','_')+'.png')
        if visual:cv2.imencode('.png',frames[local])[1].tofile(path)
        lookup=dict(zip(indices,frames))
        for cfg in plan['conditions']:
            if cfg['id']=='frozen':
                original=anchor[identifier];boxes=original['boxes'];labels=original['labels'];scores=original['scores'];semantics=original['label_semantics']
            else:
                selected=window_indices(frame,count,cfg['k']);window=[lookup[i] for i in selected]
                start=perf_counter();b,l,s,semantics=runtime(window,selected.index(frame),cfg);timings[cfg['id']]+=perf_counter()-start
                boxes=b.tolist();labels=l.tolist();scores=None if s is None else s.tolist()
            row=dict(id=identifier,participant=str(participant),frame_index=frame,annotations=truth[identifier],boxes=boxes,labels=labels,scores=scores,label_semantics=semantics,visual_sample=visual,image_path=str(path) if visual else None)
            predictions[cfg['id']].append(row)
            if writers:writers[cfg['id']].add(comparison(frames[local],row,f'{cfg["id"]} quadro {frame}'))
    try:
        if phase=='selection_images':
            for sample in items:
                frames,local,indices=read_window(sample,maximum)
                process(sample['participant'],sample['frame_index'],frames,local,indices,sample['frame_count'],True)
        else:
            for video in items:
                meta=probe_video(video['video_path'])
                writers={c['id']:PlayableWriter(batch/f'{c["id"]}__video_{video["participant"]}.mp4',(meta['width']*2,meta['height']+36),meta['fps']) for c in plan['conditions']}
                try:
                    for frame,frames,local,indices in stream_windows(video,maximum):
                        process(video['participant'],frame,frames,local,indices,meta['frame_count'],frame%100==0 or frame==meta['frame_count']-1,writers)
                        if frame%300==0:print('VIDEO',plan['key'],phase,video['participant'],frame,flush=True)
                    media.extend(w.close(meta['frame_count']) for w in writers.values())
                except Exception:
                    for writer in writers.values():
                        try:writer.writer.close()
                        except Exception:pass
                    raise
                for cid,rows in predictions.items():save(batch/f'predicoes_{cid}.json',rows)
        save(batch/'midias.json',media);finish(batch,plan,predictions,timings)
        links=''.join(f'<h2>{Path(m["path"]).stem}</h2><video controls preload="metadata" width="960" src="{Path(m["path"]).name}"></video>' for m in media)
        (batch/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>Pequenos: anotações à esquerda, detecções à direita</h1><p><a href="relatorio.pdf">PDF</a> | <a href="imagens/index.html">Galeria</a></p>'+links,encoding='utf-8')
        verify_files(plan['sources']);verify_files({ROOT/p:h for p,h in plan['code'].items()})
        verify_files({origin['path']:origin['sha256'],origin['plan']:origin['plan_sha256']})
    except Exception as error:
        for cid,rows in predictions.items():save(batch/f'parcial_{cid}.json',rows)
        save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
    finally:clear_cache()
    return str(batch)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
    if INDEX.exists():index=read(INDEX)
    else:
        plans=build_plans()
        index=dict(status='prepared',plans=plans,panels={},inventory_sha256=file_digest(INVENTORY))
        save(INDEX,index)
    if args.prepare:
        print('PREPARED',list(index['plans']));return
    if file_digest(INVENTORY)!=index['inventory_sha256']:raise ValueError('inventory changed')
    inventory=read(INVENTORY);plans=copy.deepcopy(index['plans'])
    for phase in ('selection_images','selection','final'):
        if phase=='selection':
            for key,plan in plans.items():
                summary=read(Path(index['panels'][key+'/selection_images'])/'resumo.json')
                chosen=choose_candidate(summary['trials'],'selection_images')
                plan['conditions']=[c for c in plan['conditions'] if c['id'] in ('frozen','k1',chosen)]
                plan['models']={k:v for k,v in plan['models'].items() if k in {c['id'] for c in plan['conditions']}}
        if phase=='final':
            for key,plan in plans.items():
                selection=Path(index['panels'][key+'/selection']);summary=read(selection/'resumo.json')
                locked=dict(freeze(summary['trials'],'selection'),conditions=plan['conditions'],models=plan['models'],reference=plan['reference'],
                            selection_summary_sha256=file_digest(selection/'resumo.json'))
                path=selection/'congelamento.json'
                if path.exists() and read(path)!=locked:raise ValueError('freeze changed')
                save(path,locked);plan['freeze']=locked
            index['freezes']={key:plan['freeze'] for key,plan in plans.items()};save(INDEX,index)
        items=[s for s in inventory['samples' if phase=='selection_images' else 'videos'] if s['split']==('selection' if phase=='selection_images' else phase)]
        jobs={key:plan for key,plan in plans.items() if key+'/'+phase not in index['panels']}
        with ProcessPoolExecutor(max_workers=3) as pool:
            futures={pool.submit(run_panel,plan,items,phase):key for key,plan in jobs.items()}
            for future in as_completed(futures):
                key=futures[future];index['panels'][key+'/'+phase]=future.result();index['status']=phase+'_running';save(INDEX,index)
                print('PANEL DONE',key,phase,index['panels'][key+'/'+phase],flush=True)
    index['status']='computed_pending_audit';save(INDEX,index)


if __name__=='__main__':main()
