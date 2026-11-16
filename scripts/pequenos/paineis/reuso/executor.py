"""Export the proven duplicate Blobs control without recomputing optical flow."""
import copy
from pathlib import Path
from time import perf_counter
import cv2
from threadpoolctl import threadpool_limits
from scripts.pequenos.paineis.painel import (
    ROOT,read,save,file_digest,validate_inputs,replay,Predictor,stamp,finish,verify_files,
    PlayableWriter,stream_windows,probe_video,comparison,clear_cache)
from scripts.pequenos.paineis.reuso.identidade import certify


def run_identical_panel(plan,items,phase):
    if plan['key']!='blobs_classico' or phase not in ('selection','final'):
        raise ValueError('operational amendment restricted to Blobs classic videos')
    cv2.setNumThreads(2)
    with threadpool_limits(limits=1):
        return _run(plan,items,phase)


def _run(plan,items,phase):
    plan=copy.deepcopy(plan)
    for source in Path(__file__).parent.glob('*.py'):
        plan['code'][source.relative_to(ROOT).as_posix()]=file_digest(source)
    truth=validate_inputs(plan,items,phase)
    anchor,origin=replay(plan,phase,truth,items)
    proof=certify(plan,origin)
    if proof['aliases']!={'r4c01':'frozen'}:
        raise ValueError('unexpected duplicate identity')
    remaining=[c for c in plan['conditions'] if c['id'] not in ('frozen',*proof['aliases'])]
    if len(remaining)!=1 or remaining[0]['id']!='k1' or remaining[0]['k']!=1:
        raise ValueError('expected native k1 control')
    directory=ROOT/'resultados/videos/blobs_pequenos'/('selecao' if phase=='selection' else 'final')
    batch=directory/stamp();batch.mkdir(parents=True)
    plan.update(phase=phase,samples=[dict(id=i) for i in truth],items=items,
                evaluation_scope=phase+'_historically_exposed',anchor_replay=origin,
                identical_condition_replay=proof)
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
    for name,digest in plan['code'].items():
        prefix='algoritmos/hibridos/historico/paineis_pequenos' if name.startswith('algoritmos/') else 'scripts/historico/paineis_pequenos'
        target=ROOT/prefix/digest/name;target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():target.write_bytes((ROOT/name).read_bytes())
        if file_digest(target)!=digest:raise ValueError('archive mismatch')
    runtime=Predictor(plan);predictions={c['id']:[] for c in plan['conditions']}
    timings={c['id']:None if c['id'] in ('frozen',*proof['aliases']) else 0. for c in plan['conditions']}
    targets=batch/'alvos';targets.mkdir();media=[]
    try:
        for video in items:
            meta=probe_video(video['video_path'])
            writers={cid:PlayableWriter(batch/f'{cid}__video_{video["participant"]}.mp4',(meta['width']*2,meta['height']+36),meta['fps']) for cid in predictions}
            try:
                for frame,frames,local,_ in stream_windows(video,1):
                    identifier=f'{video["participant"]}:{frame}';visual=frame%100==0 or frame==meta['frame_count']-1
                    path=targets/(identifier.replace(':','_')+'.png')
                    if visual:cv2.imencode('.png',frames[local])[1].tofile(path)
                    for cfg in plan['conditions']:
                        cid=cfg['id']
                        if cid in ('frozen',*proof['aliases']):
                            original=anchor[identifier]
                            boxes,labels,scores,semantics=(original[k] for k in ('boxes','labels','scores','label_semantics'))
                        else:
                            start=perf_counter();b,l,s,semantics=runtime(frames,local,cfg)
                            timings[cid]+=perf_counter()-start
                            boxes=b.tolist();labels=l.tolist();scores=None if s is None else s.tolist()
                        row=dict(id=identifier,participant=str(video['participant']),frame_index=frame,
                                 annotations=truth[identifier],boxes=boxes,labels=labels,scores=scores,
                                 label_semantics=semantics,visual_sample=visual,image_path=str(path) if visual else None)
                        predictions[cid].append(row)
                        writers[cid].add(comparison(frames[local],row,f'{cid} quadro {frame}'))
                    if frame%300==0:print('VIDEO IDENTICAL REPLAY',phase,video['participant'],frame,flush=True)
                media.extend(w.close(meta['frame_count']) for w in writers.values())
            except Exception:
                for writer in writers.values():
                    try:writer.writer.close()
                    except Exception:pass
                raise
            for cid,rows in predictions.items():save(batch/f'predicoes_{cid}.json',rows)
        save(batch/'midias.json',media);finish(batch,plan,predictions,timings)
        links=''.join(f'<h2>{Path(m["path"]).stem}</h2><video controls preload="metadata" width="960" src="{Path(m["path"]).name}"></video>' for m in media)
        (batch/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>Blobs clássico — condições idênticas documentadas</h1><p>frozen e r4c01 reutilizam as mesmas predições verificadas. Não são execuções independentes.</p><p><a href="relatorio.pdf">PDF</a> | <a href="imagens/index.html">Galeria</a></p>'+links,encoding='utf-8')
        verify_files(plan['sources']);verify_files({ROOT/p:h for p,h in plan['code'].items()})
        verify_files({origin['path']:origin['sha256'],origin['plan']:origin['plan_sha256']})
    except Exception as error:
        for cid,rows in predictions.items():save(batch/f'parcial_{cid}.json',rows)
        save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
    finally:clear_cache()
    return str(batch)
