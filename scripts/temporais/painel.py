"""Frozen post-development image panels and full visible video comparisons."""
from pathlib import Path
import importlib,json
from importlib.metadata import version
from concurrent.futures import ProcessPoolExecutor,as_completed
from time import perf_counter
import cv2,joblib,numpy as np
from algoritmos.temporal.agregacao import aggregate,window_indices,validate_config
from algoritmos.hibridos.individuos_temporal import predict
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.ciclo import INDEX
from scripts.temporais.frames import read_window,file_digest,clear_cache,probe_video
from scripts.temporais.executar import annotations,finish,stamp
from scripts.temporais.videos import stream_windows,PlayableWriter,select_video_candidates,freeze_selection
from scripts.analise.imagens_temporais import comparison
from scripts.temporais.proveniencia import snapshot


class FrozenPredictor:
    def __init__(self,reference,models):
        self.reference=reference;self.models={};self.module=importlib.import_module('scripts.temporais.'+reference['family'])
        if models:
            for cid,item in models.items():
                if file_digest(item['model_file'])!=item['model_sha256']:raise ValueError('frozen model changed')
                model=joblib.load(item['model_file'])
                if model['family']!=reference['family'] or model['schema']!='temporal_individuals_v1':raise ValueError('model family/schema mismatch')
                if model['config']!=reference['config'] or model['source_loader']!=reference['loader'] or model['training_target_classes']!=[0,2]:raise ValueError('model/reference training contract mismatch')
                if not model.get('runtime_hashes') or any(file_digest(ROOT/path)!=digest for path,digest in model['runtime_hashes'].items()):raise ValueError('trained runtime source changed')
                if any(version(package)!=expected for package,expected in model['runtime_versions'].items()):raise ValueError('trained runtime environment changed')
                self.models[cid]=model
        else:self.reference=self.module.load_reference(reference)
    def __call__(self,frames,target,condition):
        if self.models:
            model=self.models[condition['id']];image,_=aggregate(frames,target,condition)
            boxes,labels,scores=predict(image,model)
            return dict(boxes=boxes,labels=labels,scores=scores,label_semantics=model['label_semantics'])
        return self.module.predict_window(frames,target,self.reference,condition)


def post_development_plan(index,key):
    stage=Path(index['rounds'][key+'/round4']);plan=read(stage/'plano.json')
    plan=dict(plan,round=5,evaluation_scope='selection_images_historically_exposed',phase='selection_images')
    models={}
    if plan['variant']=='hibrido':
        training=read(stage/'treinamento.json')
        models={cid:dict(model_file=item['model_path'],model_sha256=item['model_sha256']) for cid,item in training['results'].items()}
    plan['models']=models;return plan


def image_panel(plan,samples,phase):
    if phase not in ('selection_images','historical_panel'):raise ValueError('invalid image panel')
    expected='selection' if phase=='selection_images' else 'validation'
    if any(s['split']!=expected for s in samples):raise ValueError('panel partition mismatch')
    checked=set()
    for sample in samples:
        for kind in ('video','annotation'):
            identity=(sample[kind+'_path'],sample[kind+'_sha256'])
            if identity not in checked:
                if file_digest(identity[0])!=identity[1]:raise ValueError('panel source changed')
                checked.add(identity)
    branch=plan['family']+('_hibrido' if plan['variant']=='hibrido' else '')+'_temporal'
    batch=ROOT/'resultados/frame-to-frame'/branch/phase/stamp();batch.mkdir(parents=True)
    plan=dict(plan,samples=samples,phase=phase,evaluation_scope=phase+'_historically_exposed',provenance=snapshot());save(batch/'plano.json',plan)
    runtime=FrozenPredictor(plan['reference'],plan['models']);predictions={c['id']:[] for c in plan['conditions']};timings={c['id']:0. for c in plan['conditions']}
    targets=batch/'alvos';targets.mkdir();maximum=max(c['k'] for c in plan['conditions'])
    try:
        for sample in samples:
            frames,local,indices=read_window(sample,maximum);lookup=dict(zip(indices,frames));truth=annotations(sample)
            path=targets/(sample['id'].replace(':','_')+'.png');cv2.imencode('.png',frames[local])[1].tofile(path)
            for cfg in plan['conditions']:
                selected=window_indices(sample['frame_index'],sample['frame_count'],cfg['k']);window=[lookup[i] for i in selected];target=selected.index(sample['frame_index'])
                start=perf_counter();result=runtime(window,target,cfg);timings[cfg['id']]+=perf_counter()-start
                predictions[cfg['id']].append(dict(id=sample['id'],participant=sample['participant'],frame_index=sample['frame_index'],image_path=str(path),annotations=truth,boxes=result['boxes'].tolist(),labels=result['labels'].tolist(),scores=None if result['scores'] is None else result['scores'].tolist(),label_semantics=result['label_semantics']))
        finish(batch,plan,predictions,timings)
    finally:clear_cache()
    return batch


def video_panel(plan,videos,phase):
    if phase not in ('selection','final') or any(v['split']!=phase for v in videos):raise ValueError('video partition mismatch')
    if len(plan['conditions'])!=2:raise ValueError('paired video conditions required')
    if phase=='final' and not plan.get('freeze'):raise ValueError('final requires frozen selection')
    if phase=='final':
        frozen=plan['freeze']
        if frozen.get('conditions')!=[validate_config(c) for c in plan['conditions']] or frozen.get('references')!={**plan['models'],'native_reference':plan['reference']}:raise ValueError('frozen parameters or references changed')
    if len(videos)>4 or sum(len(v['annotations']) for v in videos)>(5850 if phase=='selection' else 5910):raise ValueError('video frame budget exceeded')
    for v in videos:
        if file_digest(v['video_path'])!=v['video_sha256']:raise ValueError('video changed')
        if [a['frame_index'] for a in v['annotations']]!=list(range(probe_video(v['video_path'])['frame_count'])):raise ValueError('annotation coverage mismatch')
        for annotation in v['annotations']:
            if file_digest(annotation['path'])!=annotation['sha256']:raise ValueError('annotation changed')
    branch=plan['family']+('_hibrido' if plan['variant']=='hibrido' else '')+'_temporal'
    batch=ROOT/'resultados/videos'/branch/('selecao' if phase=='selection' else 'final')/stamp();batch.mkdir(parents=True)
    plan=dict(plan,videos=videos,phase=phase,evaluation_scope=phase+'_videos_historically_exposed',samples=[dict(id=f'{v["participant"]}:{a["frame_index"]}') for v in videos for a in v['annotations']])
    plan['provenance']=snapshot()
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
    runtime=FrozenPredictor(plan['reference'],plan['models']);predictions={c['id']:[] for c in plan['conditions']};timings={c['id']:0. for c in plan['conditions']};media=[]
    maximum=max(c['k'] for c in plan['conditions']);targets=batch/'alvos';targets.mkdir()
    for video in videos:
        metadata=probe_video(video['video_path']);writers={c['id']:PlayableWriter(batch/f'{c["id"]}__video_{video["participant"]}.mp4',(metadata['width']*2,metadata['height']+36),metadata['fps']) for c in plan['conditions']}
        try:
            for frame,frames,local,indices in stream_windows(video,maximum):
                lookup=dict(zip(indices,frames));ann=video['annotations'][frame];sample=dict(metadata,annotation_path=ann['path']);truth=annotations(sample)
                visual=frame%100==0 or frame==metadata['frame_count']-1;target_path=targets/f'{video["participant"]}_{frame}.png'
                if visual:cv2.imencode('.png',frames[local])[1].tofile(target_path)
                for cfg in plan['conditions']:
                    selected=window_indices(frame,metadata['frame_count'],cfg['k']);window=[lookup[i] for i in selected];target=selected.index(frame)
                    start=perf_counter();result=runtime(window,target,cfg);timings[cfg['id']]+=perf_counter()-start
                    row=dict(id=f'{video["participant"]}:{frame}',participant=video['participant'],frame_index=frame,annotations=truth,boxes=result['boxes'].tolist(),labels=result['labels'].tolist(),scores=None if result['scores'] is None else result['scores'].tolist(),label_semantics=result['label_semantics'],visual_sample=visual,image_path=str(target_path) if visual else None)
                    predictions[cfg['id']].append(row);writers[cfg['id']].add(comparison(frames[local],row,f'{cfg["id"]} quadro {frame}'))
                if frame%200==0:print('VIDEO',plan['family'],plan['variant'],phase,video['participant'],frame,metadata['frame_count'],flush=True)
            for writer in writers.values():media.append(writer.close(metadata['frame_count']))
        except Exception as error:
            for writer in writers.values():writer.writer.close()
            for cid,rows in predictions.items():save(batch/f'parcial_{cid}.json',rows)
            save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
        # Durable predictions after each complete participant.
        for cid,rows in predictions.items():save(batch/f'predicoes_{cid}.json',rows)
    save(batch/'midias.json',media);finish(batch,plan,predictions,timings)
    links=''.join(f'<h2>{Path(m["path"]).stem}</h2><video controls preload="metadata" width="960" src="{Path(m["path"]).name}"></video>' for m in media)
    (batch/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Vídeos temporais</title><h1>Anotações à esquerda; detecções à direita</h1>'+links,encoding='utf-8')
    return batch


def _video_job(plan,videos,phase):
    from threadpoolctl import threadpool_limits
    cv2.setNumThreads(video_opencv_threads())
    with threadpool_limits(limits=1):return video_panel(plan,videos,phase)


def _image_job(plan,samples,phase):
    from threadpoolctl import threadpool_limits
    cv2.setNumThreads(video_opencv_threads())
    with threadpool_limits(limits=1):return image_panel(plan,samples,phase)


def video_worker_count(cpu_count=None):
    import os
    count=(os.cpu_count() or 1) if cpu_count is None else cpu_count
    return min(4,max(1,count//8))


def video_opencv_threads(cpu_count=None):
    import os
    count=(os.cpu_count() or 1) if cpu_count is None else cpu_count
    return max(1,min(4,count//video_worker_count(count)-4))


def execute_video_phase(jobs,index,phase,job_function=None):
    """Only the parent writes the shared index; workers have separate batches."""
    errors=[]
    with ProcessPoolExecutor(max_workers=video_worker_count()) as pool:
        worker=job_function or _video_job
        futures={pool.submit(worker,plan,items,phase):key for key,plan,items in jobs}
        for future in as_completed(futures):
            key=futures[future]
            try:
                batch=future.result();index['panels'][key+'/'+phase]=str(batch);save(INDEX,index)
                print('PANEL PHASE DONE',key,phase,str(batch),flush=True)
            except Exception as error:errors.append(dict(track=key,error=repr(error)))
    if errors:
        index['video_errors']=errors;save(INDEX,index);raise RuntimeError(str(errors))


def run_panels():
    cv2.setNumThreads(2);index=read(INDEX);index.setdefault('panels',{})
    if any(f'{family}_{variant}/round5' not in index['rounds'] for family in ('limiarizacao','blobs','watershed') for variant in ('classico','hibrido')):raise ValueError('all round5 validations must precede panels')
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    plans={}
    for family in ('limiarizacao','blobs','watershed'):
        for variant in ('classico','hibrido'):
            key=f'{family}_{variant}';plan=post_development_plan(index,key)
            plan['parallel_tracks']=video_worker_count()
            plan['video_runtime']=dict(opencv_threads=video_opencv_threads(),blas_threads=1,encoder_threads_per_writer=2)
            plans[key]=plan
    snapshot()
    for phase in ('historical_panel','selection_images'):
        split='validation' if phase=='historical_panel' else 'selection'
        samples=[s for s in inventory['samples'] if s['split']==split]
        jobs=[(key,plan,samples) for key,plan in plans.items() if key+'/'+phase not in index['panels']]
        if jobs:execute_video_phase(jobs,index,phase,job_function=_image_job)
    for key,plan in plans.items():
        selected=select_video_candidates({'split':'selection'},read(Path(index['panels'][key+'/selection_images'])/'resumo.json'))
        plan['conditions']=[selected['control'],selected['temporal']]
        if plan['models']:plan['models']={c['id']:plan['models'][c['id']] for c in plan['conditions']}
    # Freeze every track before starting any final video evaluation.
    snapshot()
    for phase in ('selection','final'):
        jobs=[]
        for key,plan in plans.items():
            if phase=='final':
                selection=read(Path(index['panels'][key+'/selection'])/'resumo.json')
                frozen=freeze_selection(dict(selection,split='selection'),{**plan['models'],'native_reference':plan['reference']})
                freeze_path=Path(index['panels'][key+'/selection'])/'congelamento.json'
                if freeze_path.exists() and read(freeze_path)!=frozen:raise ValueError('selection freeze differs')
                save(freeze_path,frozen);plan['freeze']=frozen
            if key+'/'+phase not in index['panels']:jobs.append((key,plan,[v for v in inventory['videos'] if v['split']==phase]))
        if jobs:execute_video_phase(jobs,index,phase)
    index['status']='all_computed_pending_final_audit';save(INDEX,index)

if __name__=='__main__':run_panels()
