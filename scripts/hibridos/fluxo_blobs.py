"""Frozen image selection followed by watchable full selection/final videos."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
from contextlib import ExitStack
import html
import joblib
import cv2
import numpy as np
import sklearn
import skimage
import imageio_ffmpeg
from algoritmos.hibridos import blobs as algorithm
from algoritmos.hibridos.features import describe
from algoritmos.hibridos.learning import predict_record
from algoritmos.hibridos.treinamento import training_record,evaluated_row,summarize
from scripts.hibridos.blobs_sequencia import latest,read,evidence_rows,context
from scripts.hibridos.executar_rodada import ROOT,save,digest,MANIFEST
from scripts.limiarizacao.hibrido import load_sample,read_manifest
from scripts.limiarizacao import executar_videos as classic
from scripts.analise.relatorio_selecao_videos_blobs_hibrido import report


def timestamp():return 'batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def canonical(item):
    from copy import deepcopy
    config=deepcopy(item['config']);config.pop('id',None)
    for key in ('id','bloco','referencia','perfil_forma'):config.get('classic',{}).pop(key,None)
    return json.dumps({'config':config,'options':item['options'],'threshold':float(item['threshold'])},sort_keys=True)


def shortlist(results,limit=5):
    rows=sorted(results,key=lambda r:-r['aggregate']['por_grupo']['individuos']['f1'])
    if len(rows)>limit and rows[limit-1]['aggregate']['por_grupo']['individuos']['f1']==rows[limit]['aggregate']['por_grupo']['individuos']['f1']:
        raise ValueError('exact tie at selection boundary; researcher decision required')
    return [r['id'] for r in rows[:limit]]


def assert_partitions(training,selection,final):
    groups=[set(training),set(selection),set(final)]
    if any(groups[i]&groups[j] for i,j in ((0,1),(0,2),(1,2))):raise ValueError('participant leakage across stages')


def collect():
    initial=latest(0);items=[]
    for trial in read(initial/'selecao_interna.json'):
        items.append({'config':read(initial/'plano.json')['config'],'options':trial['options'],'threshold':trial['threshold'],'origin':'round0'})
    for n in range(1,6):
        for row in read(latest(n)/'plano.json')['candidates']:
            items.append({k:row[k] for k in ('config','options','threshold')}|{'origin':row['id']})
    unique={}
    for item in items:
        key=canonical(item)
        if key in unique:unique[key]['origins'].append(item['origin'])
        else:unique[key]={k:item[k] for k in ('config','options','threshold')}|{'id':f's{len(unique)+1:03d}','origins':[item['origin']]}
    return list(unique.values())


def versions():return {'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}


def store_model(model,directory,code):
    directory.mkdir(parents=True,exist_ok=False);joblib.dump(model,directory/'model.joblib')
    save(directory/'model.json',{'sha256':digest(directory/'model.joblib'),'config':model['config'],'groups':model['groups'],
        'versions':versions(),'code':code,'options':model['options'],'threshold':model['threshold'],'counts':model['counts']})


def preflight():
    train,_,initial,base,code=context()
    selection=read(ROOT/'scripts/blobs/selecao/plano.json')
    video_plans={stage:read(ROOT/f'scripts/blobs/videos/plano_{stage}.json') for stage in ('selecao','final')}
    assert_partitions({s['group_id'] for s in train},{r['video_id'] for r in selection['quadros']},{v['video_id'] for v in video_plans['final']['videos']})
    assert len(selection['quadros'])==60
    for row in selection['quadros']:
        for file_key,hash_key in (('imagem','imagem_sha256'),('anotacao','anotacao_sha256')):
            if digest(ROOT/row[file_key])!=row[hash_key]:raise ValueError('selection source changed')
    for p in (Path(__file__),ROOT/'scripts/analise/relatorio_selecao_videos_blobs_hibrido.py',ROOT/'scripts/limiarizacao/executar_videos.py',ROOT/'scripts/limiarizacao/inspecionar_imagem.py'):
        code[p.relative_to(ROOT).as_posix()]=digest(p)
    return train,selection,video_plans,code,base['sources']


def select_images():
    train,selection,video_plans,code,sources=preflight();items=collect();stamp=timestamp()
    directory=ROOT/'resultados/frame-to-frame/blobs_hibrido/selecao'/stamp;directory.mkdir(parents=True,exist_ok=False)
    models=ROOT/'algoritmos/hibridos/modelos/blobs/selecao'/stamp
    plan={'stage':'selecao_imagens','candidates':items,'images':selection['quadros'],'code':code,'training_sources':sources,
          'criterion':'top five pooled individual F1; boundary tie stops; no new parameters','budget':{'configurations':len(items),'images':60},
          'train_groups':sorted({s['group_id'] for s in train}),'selection_videos':['13','29','52','54'],'final_videos':['14','24','38','82'],
          'exposure':'historically observed data; selection is not independent evaluation'}
    from scripts.hibridos.versoes import archive_sources
    plan['code_archives']=archive_sources(code,'blobs','selecao',stamp)
    save(directory/'plano.json',plan);save(directory/'execucao.json',{'status':'running'})
    train_cache={};image_cache={};results=[];models_info=[]
    for item in items:
        key=json.dumps(item['config'],sort_keys=True)
        if key not in train_cache:
            records=[]
            for sample in train:
                image,anns,_=load_sample(sample);ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in anns],float).reshape(-1,5)
                records.append(training_record(image,algorithm.generate_candidates(image,item['config']),ann,sample))
            train_cache[key]=records
        model=algorithm.train(train_cache[key],item['options'],item['config'],item['threshold'])
        model_dir=models/item['id'];store_model(model,model_dir,code);loaded=algorithm.load_model(model_dir)
        rows=[];seconds=0.
        for index,s in enumerate(selection['quadros']):
            sample={'video_id':s['video_id'],'frame':s['quadro'],'group_id':s['video_id'],'split':'validation','image':ROOT/s['imagem'],'annotation':ROOT/s['anotacao']}
            cache_key=(key,index)
            if cache_key not in image_cache:
                image,anns,_=load_sample(sample);ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in anns],float).reshape(-1,5)
                start=perf_counter();boxes=algorithm.generate_candidates(image,item['config']);features=describe(image,boxes);elapsed=perf_counter()-start
                image_cache[cache_key]=(image,ann,{'boxes':boxes,'features':features},elapsed)
            image,ann,record,elapsed=image_cache[cache_key];start=perf_counter();boxes,labels,_=predict_record(record,loaded,item['threshold']);seconds+=elapsed+perf_counter()-start
            if index==0:
                b,l,_=algorithm.predict(image,loaded);np.testing.assert_array_equal(boxes,b);np.testing.assert_array_equal(labels,l)
            rows.append(evaluated_row({**sample,'annotations':ann},boxes,labels))
        save(directory/f"predicoes_{item['id']}.json",rows)
        assert summarize(rows)==summarize(evidence_rows(read(directory/f"predicoes_{item['id']}.json")))
        results.append({'id':item['id'],'seconds':seconds,**summarize(rows)})
        models_info.append({**item,'model':str(model_dir.relative_to(ROOT)),'sha256':digest(model_dir/'model.joblib')})
        save(directory/'parciais.json',results)
        print(f"selection {len(results)}/{len(items)} {item['id']} F1={results[-1]['aggregate']['por_grupo']['individuos']['f1']:.6f}",flush=True)
    save(directory/'modelos.json',models_info)
    chosen=shortlist(results)
    save(directory/'resumo.json',{'stage':'Seleção em imagens','description':f'{len(items)} configurações distintas, 60 imagens dos vídeos 13, 29, 52 e 54. Parâmetros definidos nos rounds; ajuste apenas nos participantes de treino.','results':results,'selected':chosen})
    save(directory/'congelamento.json',{'models':[m for identity in chosen for m in models_info if m['id']==identity],
        'criterion':'five highest image-selection F1; same five continue through video selection and final; no retuning',
        'video_plans':video_plans,'image_selection_summary_sha256':digest(directory/'resumo.json'),'code':code,'training_sources':sources})
    for path,value in sources.items():
        if digest(path)!=value:raise ValueError('training source changed')
    save(directory/'verificacao.json',{'evaluations':60*len(items),'serialized_metrics_verified':True,'cached_inference_equivalence_checks':len(items),'training_files_unchanged':len(sources)})
    report(directory);save(directory/'execucao.json',{'status':'completed','selected':chosen})
    print(f'SELECTION COMPLETE {directory} selected={chosen}',flush=True)
    return directory


def annotation_array(rows):
    return np.array([[r['classe'],*[r[k] for k in classic.CAMPOS_CAIXA]] for r in rows],float).reshape(-1,5)


def detection_rows(boxes,labels):
    return [{'classe':int(c),**dict(zip(classic.CAMPOS_CAIXA,map(float,b)))} for b,c in zip(boxes,labels)]


def gallery(directory,media):
    cards=[]
    for m in media:
        path=Path(m['arquivo']);relative=path.relative_to(directory.relative_to(ROOT)).as_posix()
        cards.append(f'<section><h2>{html.escape(m["id"])} · vídeo {m["video_id"]}</h2><video controls preload="metadata" width="960" src="{relative}"></video><p><a href="{relative}">Abrir MP4</a> · {m["quantidade_quadros"]} quadros · {m["fps"]} FPS</p></section>')
    (directory/'assistir.html').write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Vídeos — blobs híbrido</title><style>body{font:16px system-ui;background:#12212b;color:#eee;margin:30px}video{max-width:100%}a{color:#80d5ee}section{margin:35px 0}h2{font-size:20px}</style><h1>Blobs híbrido</h1><p>Anotações à esquerda; detecções à direita. Use os controles para pausar, avançar e ampliar.</p>'+''.join(cards)+'</html>',encoding='utf-8')


def run_videos(selection_dir,stage):
    selection_dir=Path(selection_dir).resolve();freeze=read(selection_dir/'congelamento.json')
    from algoritmos.hibridos.proveniencia import current_source_map
    freeze['code']=current_source_map(freeze['code'])
    if digest(selection_dir/'resumo.json')!=freeze['image_selection_summary_sha256']:raise ValueError('selection changed')
    if stage=='final':
        previous=read(selection_dir/'videos_selecao_concluidos.json')
        if read(ROOT/previous['directory']/'execucao.json')['status']!='completed':raise ValueError('video selection incomplete')
        video_summary=read(ROOT/previous['directory']/'resumo.json')
        ranking=sorted(video_summary['results'],key=lambda row:-row['aggregate']['por_grupo']['individuos']['f1'])
        frozen={'primary':[row['id'] for row in ranking if row['aggregate']['por_grupo']['individuos']['f1']==ranking[0]['aggregate']['por_grupo']['individuos']['f1']],'ranking':[row['id'] for row in ranking],'selection_summary_sha256':digest(ROOT/previous['directory']/'resumo.json'),'rule':'pooled individual F1; exact ties share first place; no final-data selection'}
        target=selection_dir/'congelamento_final.json'
        if target.exists():
            if read(target)!=frozen:raise ValueError('final freeze changed')
        else:save(target,frozen)
    plan=freeze['video_plans'][stage];items=freeze['models'];directory=ROOT/f'resultados/videos/blobs_hibrido/{stage}'/timestamp();directory.mkdir(parents=True,exist_ok=False)
    save(directory/'plano.json',{'stage':stage,'models':items,'videos':plan['videos'],'code':freeze['code'],'selection':str(selection_dir.relative_to(ROOT)),
        'budget':{'videos':len(plan['videos'])*len(items),'evaluations':sum(v['quantidade_quadros'] for v in plan['videos'])*len(items)},
        'codec':'libx264/yuv420p','selection_rule':freeze['criterion']})
    save(directory/'execucao.json',{'status':'running'});models={};annotations={};source_hashes={}
    for item in items:
        if digest(ROOT/item['model']/'model.joblib')!=item['sha256']:raise ValueError('model changed')
        models[item['id']]=algorithm.load_model(ROOT/item['model'])
    for video in plan['videos']:
        for source in [video,*video['anotacoes'],*video['referencias_alinhamento']]:
            path=source.get('arquivo',source.get('imagem'))
            if classic.hash_arquivo(ROOT/path)!=source['sha256']:raise ValueError('video source changed: '+path)
            source_hashes[path]=source['sha256']
        for ann in video['anotacoes']:
            annotations[(video['video_id'],ann['quadro'])]=classic.ler_anotacoes((ROOT/ann['arquivo']).read_bytes())
    save(directory/'origens.json',source_hashes)
    alignment=classic.conferir_alinhamento(plan,directory/'conferencia',cv2,np)
    media=[];by_model={item['id']:[] for item in items};times={item['id']:0. for item in items}
    (directory/'midia').mkdir()
    for video in plan['videos']:
        cap=classic.abrir_video(video,cv2);writers={};evaluations={item['id']:[] for item in items}
        with ExitStack() as stack:
            output={item['id']:stack.enter_context((directory/f"predicoes_{item['id']}_video-{video['video_id']}.jsonl").open('x',encoding='utf-8')) for item in items}
            try:
                for item in items:
                    path=directory/'midia'/f"{item['id']}__video-{video['video_id']}.mp4"
                    writer=imageio_ffmpeg.write_frames(str(path),(1280,584),fps=video['fps'],codec='libx264',pix_fmt_in='bgr24',pix_fmt_out='yuv420p',macro_block_size=1,ffmpeg_log_level='error',output_params=['-crf','20','-preset','veryfast','-movflags','+faststart','-threads','1']);writer.send(None);writers[item['id']]=writer
                number=0
                while True:
                    ok,image=cap.read()
                    if not ok:break
                    if number>=video['quantidade_quadros']:raise ValueError('extra input frames')
                    classic.conferir_quadro(image,video)
                    if hashlib.sha256(image.tobytes()).hexdigest()!=alignment['pixels_sha256'][(video['video_id'],number)]:raise ValueError('decoded pixels changed')
                    annotated=classic.caixas_anotadas(annotations[(video['video_id'],number)],640,480);ann=annotation_array(annotated);cache={}
                    for item in items:
                        identity=item['id'];model=models[identity];key=json.dumps(model['config'],sort_keys=True)
                        if key not in cache:
                            start=perf_counter();boxes=algorithm.generate_candidates(image,model['config']);cache[key]=({'boxes':boxes,'features':describe(image,boxes)},perf_counter()-start)
                        record,cost=cache[key];start=perf_counter();boxes,labels,_=predict_record(record,model,model['threshold']);times[identity]+=cost+perf_counter()-start
                        if number==0:
                            b,l,_=algorithm.predict(image,model);np.testing.assert_array_equal(boxes,b);np.testing.assert_array_equal(labels,l)
                        row=evaluated_row({'video_id':video['video_id'],'frame':number,'annotations':ann},boxes,labels)
                        output[identity].write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');evaluations[identity].append(row['evaluation'])
                        panel=classic.painel_comparativo(image,annotated,detection_rows(boxes,labels),video,number,identity,'hibrido SVM',row['evaluation']['por_grupo']['individuos'],cv2,np)
                        writers[identity].send(panel)
                        if number==0:
                            cv2.imwrite(str(directory/'midia'/f"{identity}__video-{video['video_id']}__preview.jpg"),panel)
                    number+=1
                    if number%150==0:print(f"{stage} video {video['video_id']} {number}/{video['quantidade_quadros']} x {len(items)} models",flush=True)
                if number!=video['quantidade_quadros']:raise ValueError('incomplete input video')
            finally:
                cap.release()
                for writer in writers.values():writer.close()
        for item in items:
            identity=item['id'];path=directory/'midia'/f"{identity}__video-{video['video_id']}.mp4"
            verified=classic.conferir_video_gravado(path,video,cv2);verified.update(id=identity,video_id=video['video_id'],codec_solicitado='libx264/yuv420p');media.append(verified)
            by_model[identity].append({'video_id':video['video_id'],'evaluations':evaluations[identity]})
        save(directory/'midia.json',media);gallery(directory,media)
        print(f"{stage}: video {video['video_id']} MP4s verified",flush=True)
    results=[]
    for item in items:
        identity=item['id'];video_rows=by_model[identity]
        aggregate=classic.agregar(e for v in video_rows for e in v['evaluations'])
        results.append({'id':identity,'aggregate':aggregate,'by_video':{v['video_id']:classic.agregar(v['evaluations']) for v in video_rows},'seconds':times[identity]})
    save(directory/'resumo.json',{'stage':'Vídeos de '+stage,'description':f"Cinco modelos congelados; vídeos completos {', '.join(v['video_id'] for v in plan['videos'])}. Comparações nos mesmos quadros e anotações, sem retreino.",'results':results,'selected':[i['id'] for i in items]})
    for name,h in source_hashes.items():
        if classic.hash_arquivo(ROOT/name)!=h:raise ValueError('source changed during run')
    for name,h in freeze['code'].items():
        if digest(ROOT/name)!=h:raise ValueError('source code changed during run: '+name)
    save(directory/'verificacao.json',{'original_files':len(source_hashes),'exported_videos':len(media),'full_decoding':True,'cached_inference_equivalence_checks':len(items)*len(plan['videos'])})
    report(directory);save(directory/'execucao.json',{'status':'completed','videos':len(media),'evaluations':sum(v['quantidade_quadros'] for v in plan['videos'])*len(items)})
    save(selection_dir/f'videos_{stage}_concluidos.json',{'directory':str(directory.relative_to(ROOT)),'summary_sha256':digest(directory/'resumo.json')})
    print(f'VIDEOS COMPLETE {directory}',flush=True)
    return directory


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--etapa',choices=('conferir','imagens','selecao','final'),required=True);parser.add_argument('--selecao',type=Path)
    args=parser.parse_args();cv2.setNumThreads(1)
    if args.etapa=='conferir':
        train,images,_,_,_=preflight();print(json.dumps({'train':len(train),'images':len(images['quadros']),'candidates':len(collect()),'ffmpeg':imageio_ffmpeg.get_ffmpeg_exe()}));return
    if args.etapa=='imagens':select_images()
    else:
        if not args.selecao:parser.error('--selecao is required for videos')
        run_videos(args.selecao,args.etapa)


if __name__=='__main__':main()
