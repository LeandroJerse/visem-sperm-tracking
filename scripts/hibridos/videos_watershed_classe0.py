"""Image selection, complete selection videos, freezing and final class-0 videos."""
import argparse
from contextlib import ExitStack
import hashlib,json,html
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import cv2,numpy as np,imageio_ffmpeg
from algoritmos.hibridos import watershed_classe0 as binary
from algoritmos.hibridos.features import describe
from scripts.hibridos.ciclo_watershed_classe0 import ROOT,BASE,INDEX,read,save,digest,stamp,make_images,recovery
from scripts.hibridos.versoes import archive_sources
from scripts.hibridos.fluxo_blobs import annotation_array,detection_rows,assert_partitions
from scripts.limiarizacao.hibrido import load_sample
from scripts.limiarizacao import executar_videos as classic
from scripts.analise.metricas_classe0 import evaluated_row,summarize,metric,reconstruct
from scripts.analise.agregacao_deteccao import agregar
from scripts.analise.relatorio_watershed_classe0 import report


def gallery(directory, media):
    cards=[]
    for item in media:
        relative=Path(item['arquivo']).relative_to(directory.relative_to(ROOT)).as_posix()
        cards.append(f'<section><h2>{html.escape(item["id"])} · vídeo {item["video_id"]}</h2><video controls preload="metadata" width="960" src="{relative}"></video><p><a href="{relative}">Abrir MP4</a> · {item["quantidade_quadros"]} quadros · {item["fps"]} FPS</p></section>')
    (directory/'assistir.html').write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Vídeos — watershed híbrido</title><style>body{font:16px system-ui;background:#12212b;color:#eee;margin:30px}video{max-width:100%}a{color:#80d5ee}section{margin:35px 0}h2{font-size:20px}</style><h1>Watershed híbrido</h1><p>Anotações à esquerda; detecções à direita. Use os controles para pausar, avançar e ampliar. Métrica principal: classe 0.</p>'+''.join(cards)+'</html>',encoding='utf-8')


def code_map():
    return {p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos/hibridos','scripts/hibridos','scripts/analise','scripts/limiarizacao') for p in (ROOT/folder).glob('*.py')}


def load(item):
    path=ROOT/item['model'];assert digest(path/'model.joblib')==item['sha256']
    return recovery.load_model(path) if item['condition']['kind']=='control' else binary.load_model(path)


def predict_record(record,model,item):
    return recovery.predict_record(record,model) if item['condition']['kind']=='control' else binary.predict_record(record,model)


def predict(image,model,item):
    return recovery.predict(image,model) if item['condition']['kind']=='control' else binary.predict(image,model)


def participant_result(results, stage, champion=None):
    if stage == 'final':
        if champion is None:
            raise ValueError('final report requires frozen champion')
        return next(result for result in results if result['id'] == champion)
    return max(results, key=lambda result: metric(result['summary'])['f1'])


def image_selection():
    cycle=read(INDEX)
    if cycle['status']!='rounds_completed':raise ValueError('rounds must finish first')
    if 'selection' in cycle:raise FileExistsError('selection already registered')
    items=cycle['models'];frozen=read(ROOT/'scripts/watershed/selecao/plano.json')
    video_plans={stage:read(ROOT/f'scripts/watershed/videos/plano_{stage}.json') for stage in ('selecao','final')}
    assert_partitions(load(items[0])['groups'],{v['video_id'] for v in video_plans['selecao']['videos']},{v['video_id'] for v in video_plans['final']['videos']})
    assert {r['video_id'] for r in frozen['quadros']}=={v['video_id'] for v in video_plans['selecao']['videos']}
    sources={};lookup={}
    for r in frozen['quadros']:
        for field,key in (('imagem','imagem_sha256'),('anotacao','anotacao_sha256')):
            assert digest(ROOT/r[field])==r[key];sources[r[field]]=r[key]
        sample={'video_id':r['video_id'],'frame':r['quadro'],'group_id':r['video_id'],'split':'validation','image':ROOT/r['imagem'],'annotation':ROOT/r['anotacao']};lookup[(sample['video_id'],sample['frame'])]=sample
    assert len(lookup)==60
    directory=BASE/'selecao'/stamp();directory.mkdir(parents=True);code=code_map()
    samples=[dict(sample,image=str(sample['image']),annotation=str(sample['annotation'])) for sample in lookup.values()]
    save(directory/'plano.json',{'stage':'class0_image_selection','models':items,'samples':samples,'sources':sources,'code':code,'archives':archive_sources(code,'watershed','classe0_selecao',directory.name),'video_plans':video_plans,'criterion':'class 0 pooled F1; no new parameter search'})
    save(directory/'execucao.json',{'status':'running'});cycle['selection']=str(directory.relative_to(ROOT));save(INDEX,cycle)
    cache={};results=[];predictions={}
    for item in items:
        model=load(item);rows=[]
        for i,sample in enumerate(lookup.values()):
            key=(item['condition']['pool'],sample['video_id'],sample['frame'])
            if key not in cache:
                image,anns,_=load_sample(sample);annotations=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in anns],float).reshape(-1,5)
                boxes,detail=recovery.propose(image,model['config']);cache[key]=(image,{'boxes':boxes,'features':describe(image,boxes),'origin':detail['origin'],'annotations':annotations,**sample})
            image,record=cache[key];b,l,s=predict_record(record,model,item)
            if i==0:
                expected=predict(image,model,item)
                for a,z in zip((b,l,s),expected):np.testing.assert_array_equal(a,z)
            rows.append(evaluated_row(record,b,l))
        save(directory/f'predicoes_{item["id"]}.json',rows);summary=summarize(rows);assert summarize(reconstruct(read(directory/f'predicoes_{item["id"]}.json')))==summary
        results.append({'id':item['id'],'summary':summary});predictions[item['id']]=rows
        print('IMAGE SELECTION',item['id'],metric(summary),flush=True)
    chosen=max(results,key=lambda r:metric(r['summary'])['f1'])['id']
    data={'title':'Watershed classe 0 | seleção em imagens','sections':[{'title':'60 imagens de seleção','description':'Participantes 13/29/52/54; modelos ajustados somente nos nove participantes de treino. Todos os candidatos seguem para vídeos de seleção, sem ajustar parâmetros.','results':results}],
          'decision_text':f'Maior F1 nesta etapa: {chosen}. Campeão definitivo será congelado pelos vídeos de seleção completos.',
          'notes':['Os dados possuem exposição histórica. Não se trata de teste inédito. Modelos binários emitem apenas classe 0; classes 1 e 2 permanecem avaliadas.'],
          'participant_result':next(r['summary'] for r in results if r['id']==chosen),'results':results}
    save(directory/'resumo.json',data);save(directory/'congelamento.json',{'models':items,'video_plans':video_plans,'code':code,'summary_sha256':digest(directory/'resumo.json')})
    report(directory);make_images(directory,results,predictions,SimpleNamespace(lookup=lookup))
    for path,h in sources.items():assert digest(ROOT/path)==h
    save(directory/'verificacao.json',{'source_hashes_unchanged':True,'evaluations':60*len(items),'loaded_inference_matches':True});save(directory/'execucao.json',{'status':'completed'})
    return directory


def run_videos(selection,stage):
    selection=Path(selection);freeze=read(selection/'congelamento.json');assert digest(selection/'resumo.json')==freeze['summary_sha256']
    marker=selection/f'videos_{stage}_concluidos.json'
    if marker.exists():raise FileExistsError(marker)
    items=freeze['models']
    if stage=='final':
        previous=ROOT/read(selection/'videos_selecao_concluidos.json')['directory'];assert read(previous/'execucao.json')['status']=='completed'
        result=read(previous/'resumo.json')['results'];ordered=sorted(result,key=lambda r:(-metric(r['summary'])['f1'],r['id']))
        champion=ordered[0]['id'];items=[i for i in items if i['id'] in {'s000',champion}]
        target=selection/'congelamento_final.json'
        final_freeze={'champion':champion,'models':[i['id'] for i in items],'criterion':'maximum pooled class-0 F1 on selection videos; ties retain control','selection_summary_sha256':digest(previous/'resumo.json')}
        if target.exists():assert read(target)==final_freeze
        else:save(target,final_freeze)
    plan=freeze['video_plans'][stage];directory=ROOT/f'resultados/videos/watershed_hibrido/{stage}'/stamp();directory.mkdir(parents=True)
    code=code_map();save(directory/'plano.json',{'stage':stage,'protocol':'strict class0','models':items,'videos':plan['videos'],'selection':str(selection.relative_to(ROOT)),'code':code,'archives':archive_sources(code,'watershed','classe0_videos_'+stage,directory.name),'expected_videos':len(items)*len(plan['videos'])})
    save(directory/'execucao.json',{'status':'checking_sources'});models={i['id']:load(i) for i in items};annotations={};sources={}
    for video in plan['videos']:
        for source in [video,*video['anotacoes'],*video['referencias_alinhamento']]:
            path=source.get('arquivo',source.get('imagem'));assert digest(ROOT/path)==source['sha256'];sources[path]=source['sha256']
        for ann in video['anotacoes']:annotations[(video['video_id'],ann['quadro'])]=classic.ler_anotacoes((ROOT/ann['arquivo']).read_bytes())
    save(directory/'origens.json',sources);alignment=classic.conferir_alinhamento(plan,directory/'conferencia',cv2,np)
    save(directory/'execucao.json',{'status':'running'});(directory/'midia').mkdir();media=[];evaluations={i['id']:[] for i in items};by_video={i['id']:{} for i in items};seconds={i['id']:0. for i in items}
    for video in plan['videos']:
        cap=classic.abrir_video(video,cv2);writers={};current={i['id']:[] for i in items}
        with ExitStack() as stack:
            outputs={i['id']:stack.enter_context((directory/f'predicoes_{i["id"]}_video-{video["video_id"]}.jsonl').open('x',encoding='utf-8')) for i in items}
            try:
                for item in items:
                    path=directory/'midia'/f'{item["id"]}__video-{video["video_id"]}.mp4'
                    writer=imageio_ffmpeg.write_frames(str(path),(1280,584),fps=video['fps'],codec='libx264',pix_fmt_in='bgr24',pix_fmt_out='yuv420p',macro_block_size=1,ffmpeg_log_level='error',output_params=['-crf','20','-preset','veryfast','-movflags','+faststart','-threads','1']);writer.send(None);writers[item['id']]=writer
                number=0
                while True:
                    ok,image=cap.read()
                    if not ok:break
                    if number>=video['quantidade_quadros']:raise ValueError('extra input frames')
                    classic.conferir_quadro(image,video)
                    assert hashlib.sha256(image.tobytes()).hexdigest()==alignment['pixels_sha256'][(video['video_id'],number)]
                    annotated=classic.caixas_anotadas(annotations[(video['video_id'],number)],640,480);ann=annotation_array(annotated);cache={}
                    for item in items:
                        identity=item['id'];model=models[identity];key=json.dumps(model['config'],sort_keys=True)
                        if key not in cache:
                            start=perf_counter();boxes,detail=recovery.propose(image,model['config']);cache[key]=({'boxes':boxes,'features':describe(image,boxes),'origin':detail['origin']},perf_counter()-start)
                        record,cost=cache[key];start=perf_counter();boxes,labels,scores=predict_record(record,model,item);seconds[identity]+=cost+perf_counter()-start
                        if number==0:
                            expected=predict(image,model,item)
                            for a,b in zip((boxes,labels,scores),expected):np.testing.assert_array_equal(a,b)
                        row=evaluated_row({'video_id':video['video_id'],'frame':number,'annotations':ann},boxes,labels);outputs[identity].write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n');current[identity].append(row['evaluation'])
                        panel=classic.painel_comparativo(image,annotated,detection_rows(boxes,labels),video,number,identity,'SVM | classe 0',row['evaluation']['principal']['por_classe']['0'],cv2,np);writers[identity].send(panel)
                        if number in (0,700):cv2.imwrite(str(directory/'midia'/f'{identity}__video-{video["video_id"]}__frame-{number}.jpg'),panel)
                    number+=1
                    if number%150==0:
                        save(directory/'execucao.json',{'status':'running','video':video['video_id'],'frame':number,'expected_frames':video['quantidade_quadros']})
                        print(f'{stage} VIDEO {video["video_id"]} {number}/{video["quantidade_quadros"]} x{len(items)}',flush=True)
                if number!=video['quantidade_quadros']:raise ValueError('incomplete input')
            finally:
                cap.release()
                for writer in writers.values():writer.close()
        for item in items:
            identity=item['id'];path=directory/'midia'/f'{identity}__video-{video["video_id"]}.mp4';check=classic.conferir_video_gravado(path,video,cv2);check.update(id=identity,video_id=video['video_id'],codec_solicitado='libx264/yuv420p');media.append(check)
            evaluations[identity].extend(current[identity]);by_video[identity][video['video_id']]=agregar(current[identity])
        save(directory/'midia.json',media);gallery(directory,media)
        print(f'{stage} VIDEO {video["video_id"]} MEDIA VERIFIED',flush=True)
    results=[{'id':i['id'],'summary':{'aggregate':agregar(evaluations[i['id']]),'by_video':by_video[i['id']]},'seconds':seconds[i['id']]} for i in items]
    best=participant_result(results,stage,champion if stage=='final' else None)
    data={'title':'Watershed classe 0 | vídeos '+stage,'sections':[{'title':'Vídeos completos — '+stage,'description':'Mesmos quadros e anotações para todos os modelos. IoU 0,50, classe correta, métricas somadas por classe.','results':results}],
          'decision_text':'Final sem ajuste de parâmetros; campeão previamente congelado.' if stage=='final' else 'Congelar o campeão por F1 classe 0 antes de avaliar os vídeos finais.',
          'notes':[f'Gráfico por participante: {best["id"]}.',f'{len(media)} vídeos H.264 visualizáveis; alinhamento temporal verificado antes da inferência. FPS/dimensões/contagem conferidos após gravação.',
                   'Dados historicamente observados; não é teste inédito. Detecção quadro a quadro não é tracking.',
                   'Tempos medidos junto com processamento/exportação não constituem benchmark isolado. Classes 1/2 não são objetivo do detector binário; referência preservada.'],
          'participant_result':best['summary'],'results':results}
    save(directory/'resumo.json',data)
    for path,h in {**sources,**code}.items():assert digest(ROOT/path)==h
    save(directory/'verificacao.json',{'sources_unchanged':True,'videos_fully_decoded':len(media),'equivalence_checks':len(items)*len(plan['videos']),'frames_per_model':sum(v['quantidade_quadros'] for v in plan['videos'])})
    report(directory);save(directory/'execucao.json',{'status':'completed','videos':len(media)});save(marker,{'directory':str(directory.relative_to(ROOT)),'summary_sha256':digest(directory/'resumo.json')})
    print('VIDEOS COMPLETE',directory,flush=True);return directory


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',choices=['images','selecao','final','all'],default='all');args=parser.parse_args();cv2.setNumThreads(1)
    selection=ROOT/read(INDEX)['selection'] if 'selection' in read(INDEX) else None
    if args.stage in ('images','all') and selection is None:selection=image_selection()
    if args.stage in ('selecao','all'):run_videos(selection,'selecao')
    if args.stage in ('final','all'):run_videos(selection,'final')
