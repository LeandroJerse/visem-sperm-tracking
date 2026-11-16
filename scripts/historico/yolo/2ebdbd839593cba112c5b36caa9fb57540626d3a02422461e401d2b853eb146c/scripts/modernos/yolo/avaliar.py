"""Selection/final YOLO panels under the unchanged project matching protocol."""
import argparse
import importlib.metadata
from datetime import datetime,timezone
from pathlib import Path
import cv2
from algoritmos.modernos.yolo.detector import Detector,INFERENCE
from scripts.modernos.yolo.dataset import ROOT,INVENTORY,read,save,digest,verify_artifacts
from scripts.temporais.frames import read_window,clear_cache
from scripts.temporais.executar import annotations
from scripts.temporais.videos import stream_windows,PlayableWriter
from scripts.temporais.inventario import read_annotations
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.imagens_temporais import comparison,generate_gallery

THRESHOLDS=(.05,.1,.15,.2,.25,.3,.4,.5,.6,.7)


def runtime_contract():
    files=['algoritmos/modernos/yolo/detector.py','scripts/modernos/yolo/avaliar.py',
           'scripts/analise/avaliacao_temporal.py','scripts/analise/avaliacao_individuos.py',
           'scripts/analise/avaliacao_deteccao.py','scripts/temporais/frames.py',
           'scripts/temporais/inventario.py','scripts/temporais/videos.py']
    versions={}
    for name in ('torch','torchvision','ultralytics','numpy','scipy','opencv-python'):
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    return dict(inference=INFERENCE,matching_iou=.5,code={p:digest(ROOT/p) for p in files},versions=versions)


def filtered(rows,threshold):
    result=[]
    for row in rows:
        selected=[i for i,s in enumerate(row['scores']) if s>=threshold]
        result.append(dict(row,boxes=[row['boxes'][i] for i in selected],
            labels=[row['labels'][i] for i in selected],scores=[row['scores'][i] for i in selected]))
    return result


def verify_freeze(freeze,weights,phase):
    if freeze.get('runtime')!=runtime_contract():raise ValueError('inference/evaluation contract changed after selection')
    required='selection_images' if phase=='selection' else 'selection'
    if freeze.get('phase')!=required or freeze.get('weights_sha256')!=digest(weights):
        raise ValueError('wrong selection phase or changed weights')
    if freeze.get('inventory_sha256')!=digest(INVENTORY):raise ValueError('inventory changed after selection')
    if freeze.get('confidence') not in THRESHOLDS:raise ValueError('unplanned confidence')
    verify_artifacts(freeze['sources'])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--weights',type=Path,required=True)
    parser.add_argument('--phase',choices=('selection_images','selection','final'),required=True)
    parser.add_argument('--freeze',type=Path)
    args=parser.parse_args();weights=args.weights.resolve(strict=True)
    if args.phase!='selection_images' and not args.freeze:parser.error('--freeze is mandatory after selection_images')
    locked=read(args.freeze) if args.freeze else None
    if locked:verify_freeze(locked,weights,args.phase)
    confidence=locked['confidence'] if locked else .01
    batch=ROOT/'resultados/modernos/yolo'/args.phase/('batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    batch.mkdir(parents=True);targets=batch/'alvos';targets.mkdir()
    inventory=read(INVENTORY);sources={str(INVENTORY):digest(INVENTORY),str(weights):digest(weights)}
    model=Detector(weights);rows=[];media=[]
    plan=dict(phase=args.phase,weights=str(weights),weights_sha256=digest(weights),
        inventory_sha256=digest(INVENTORY),confidence=confidence,thresholds=THRESHOLDS,
        historical_exposure=True,model='YOLO11s',label_semantics='individual_only',
        runtime=runtime_contract(),
        freeze_sha256=digest(args.freeze) if args.freeze else None)
    save(batch/'plano.json',plan)
    try:
        if args.phase=='selection_images':
            for sample in inventory['samples']:
                if sample['split']!='selection':continue
                verify_artifacts({sample['annotation_path']:sample['annotation_sha256']})
                sources[sample['annotation_path']]=sample['annotation_sha256']
                frames,local,_=read_window(sample,1);image=frames[local]
                image_path=targets/(sample['id'].replace(':','_')+'.png')
                cv2.imencode('.png',image)[1].tofile(image_path)
                rows.append(dict(id=sample['id'],participant=sample['participant'],frame_index=sample['frame_index'],
                    image_path=str(image_path),annotations=annotations(sample),**model.predict(image,.01)))
            trials=[]
            for threshold in THRESHOLDS:
                candidates=filtered(rows,threshold)
                summary=evaluate_predictions(candidates,{r['id']:r['annotations'] for r in candidates})
                trials.append(dict(confidence=threshold,summary=summary))
            best=min(trials,key=lambda t:(-(t['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0),abs(t['confidence']-.25),t['confidence']))
            save(batch/'busca_confianca.json',trials)
            save(batch/'predicoes_brutas.json',rows)
            confidence=best['confidence'];rows=filtered(rows,confidence)
        else:
            for video in inventory['videos']:
                if video['split']!=args.phase:continue
                writer=PlayableWriter(batch/f'yolo__video_{video["participant"]}.mp4',(video['width']*2,video['height']+36),video['fps'])
                for frame,frames,local,_ in stream_windows(video,1):
                    annotation=video['annotations'][frame]
                    verify_artifacts({annotation['path']:annotation['sha256']});sources[annotation['path']]=annotation['sha256']
                    truth=[[c,(x-w/2)*video['width'],(y-h/2)*video['height'],w*video['width'],h*video['height']]
                           for c,x,y,w,h in read_annotations(Path(annotation['path']))]
                    image=frames[local];visual=frame%100==0 or frame==video['frame_count']-1
                    image_path=targets/f'{video["participant"]}_{frame}.png'
                    if visual:cv2.imencode('.png',image)[1].tofile(image_path)
                    row=dict(id=f'{video["participant"]}:{frame}',participant=video['participant'],frame_index=frame,
                        annotations=truth,image_path=str(image_path) if visual else None,visual_sample=visual,**model.predict(image,confidence))
                    rows.append(row);writer.add(comparison(image,row,f'YOLO quadro {frame}'))
                media.append(writer.close(video['frame_count']))
        summary=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
        save(batch/'predicoes_yolo.json',rows);save(batch/'resumo.json',summary);save(batch/'midias.json',media)
        index=read(ROOT/'resultados/paineis_pequenos_20261020.json');controls=[]
        for key in index['plans']:
            original=Path(index['panels'][key+'/'+args.phase])
            locked_id=index['freezes'][key]['winner']
            records=read(original/f'predicoes_{locked_id}.json')
            if {r['id']:r['annotations'] for r in rows}!={r['id']:r['annotations'] for r in records}:raise ValueError('comparison population mismatch')
            controls.append(dict(track=key,condition=locked_id,path=str(original),
                prediction_sha256=digest(original/f'predicoes_{locked_id}.json'),
                summary=evaluate_predictions(records,{r['id']:r['annotations'] for r in rows})))
        save(batch/'comparacao.json',controls)
        generate_gallery(batch)
        from scripts.modernos.yolo.relatorio import report
        report(batch)
        verify_artifacts(sources)
        save(batch/'congelamento.json',dict(phase=args.phase,confidence=confidence,
            weights_sha256=digest(weights),inventory_sha256=digest(INVENTORY),sources=sources,runtime=runtime_contract()))
        save(batch/'execucao.json',dict(status='computed_pending_visual_audit',samples=len(rows)))
        print(batch,flush=True)
    except Exception as error:
        save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
    finally:clear_cache()


if __name__=='__main__':main()
