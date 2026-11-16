"""Read-only diagnosis of frozen-model small-object failures; no fitting."""
from collections import Counter
from pathlib import Path
import numpy as np
import joblib
import cv2
from PIL import Image, ImageDraw
from algoritmos.hibridos.proposals import overlap
from algoritmos.hibridos.learning import predict_record
from scripts.hibridos.predict import load_model
from scripts.hibridos.experiment import OUT, FAMILIES, read, write, digest

DEST=OUT/'diagnostico_pequenos'


def diagnose():
    DEST.mkdir(exist_ok=False)
    final=read(OUT/'round5/summary.json')['winners']
    sources=read(OUT/'round0/manifest.json')['sources']
    inputs={};details=[];training={};reference={}
    for family in FAMILIES:
        item=final[family];cache=OUT/'cache'/item['cache_key']
        for p in (cache/'records.joblib',OUT/'round5'/family/'model.joblib',OUT/'round5'/family/'predictions.json'):
            inputs[str(p)]=digest(p)
        if digest(cache/'records.joblib')!=read(cache/'complete.json')['sha256']:raise ValueError('cache changed')
        model=load_model(OUT/'round5'/family)
        records=joblib.load(cache/'records.joblib')
        sampling=item['source_sampling']
        train=[r for r in records if r['split']=='train' and
               (sampling.startswith('expanded') or (r['frame']%100==0 and (sampling=='original' or r['frame']%200==0)))]
        training[family]={'sampling':sampling,'model_counts':model['counts'],
          'by_participant':{g:{'small_annotations':sum(int(np.sum(r['annotations'][:,0]==2)) for r in train if r['group']==g),
                               'small_labeled_candidates':sum(int(np.sum(r['labels']==2)) for r in train if r['group']==g)} for g in model['groups']},
          'configuration':model['config']}
        predictions=read(OUT/'round5'/family/'predictions.json')
        for record in records:
            if record['split']!='validation':continue
            small=np.flatnonzero(record['annotations'][:,0]==2)
            if not len(small):continue
            features=record['features'][:,:model['dimensions']];boxes=record['boxes']
            scores=model['acceptance'].decision_function(features) if len(features) else np.empty(0)
            labels=model['classification'].predict(features) if len(features) else np.empty(0,int)
            accepted=scores>=model['threshold'];individual=accepted & np.isin(labels,(0,2))
            frozen=next(r for r in predictions if (r['video_id'],r['frame'])==(record['video_id'],record['frame']))
            output,classes,_=predict_record(record,model,model['threshold'])
            np.testing.assert_array_equal(output,np.array(frozen['boxes']).reshape(-1,4))
            np.testing.assert_array_equal(classes,frozen['labels'])
            matched={p['indice_anotacao'] for p in frozen['evaluation']['pares'] if p['classe_anotacao']==2}
            for index in small:
                gt=record['annotations'][index,1:];ious=overlap(boxes,[gt])[:,0]
                good=ious>=.5
                final_good=overlap(output[np.isin(classes,(0,2))],[gt])[:,0]>=.5
                if index in matched:stage='localizado'
                elif not good.any():stage='proposta_sem_iou'
                elif not np.any(good & accepted):stage='rejeicao_svm'
                elif not np.any(good & individual):stage='classe_aglomerado'
                elif not final_good.any():stage='supressao_duplicatas'
                else:stage='competicao_pareamento'
                nearest=int(ious.argmax()) if len(ious) else None
                best_box=boxes[nearest] if nearest is not None else None
                key=f"{record['video_id']}/{record['frame']}/{int(index)}"
                reference[key]={'video_id':record['video_id'],'frame':record['frame'],'annotation_index':int(index),'box':gt.tolist()}
                details.append({'key':key,'family':family,'stage':stage,'annotation':gt.tolist(),
                  'raw_iou':float(ious.max()) if len(ious) else 0.,
                  'best_box':best_box.tolist() if best_box is not None else None,
                  'area_ratio':float(best_box[2:].prod()/gt[2:].prod()) if best_box is not None else None,
                  'best_candidate_margin':float(scores[nearest]) if nearest is not None else None,
                  'threshold':model['threshold'],'best_candidate_class':int(labels[nearest]) if nearest is not None else None,
                  'viable_raw':int(good.sum()),'viable_accepted':int(np.sum(good&accepted)),
                  'viable_individual':int(np.sum(good&individual)),
                  'matched_class':next((p['classe_deteccao'] for p in frozen['evaluation']['pares'] if p['indice_anotacao']==index),None)})
    ensemble=read(OUT/'round5/fusao/predictions.json');fusion=[]
    all_predictions={f:read(OUT/'round5'/f/'predictions.json') for f in FAMILIES}
    for key,ann in reference.items():
        gt=ann['box'];viable=[];boxes=[];owners=[]
        for family,predictions in all_predictions.items():
            row=next(r for r in predictions if (r['video_id'],r['frame'])==(ann['video_id'],ann['frame']))
            for box,label in zip(row['boxes'],row['labels']):
                if label in (0,2):boxes.append(box);owners.append(family)
        boxes=np.array(boxes).reshape(-1,4);owners=np.array(owners)
        candidates=np.flatnonzero(overlap(boxes,[gt])[:,0]>=.5)
        supports=[len(set(owners[overlap(boxes,[boxes[i]])[:,0]>=.3])) for i in candidates]
        result=next(r for r in ensemble if (r['video_id'],r['frame'])==(ann['video_id'],ann['frame']))
        matched=any(p['indice_anotacao']==ann['annotation_index'] for p in result['evaluation']['pares'])
        stage=('localizado' if matched else 'nenhum_metodo_localiza' if not len(candidates)
               else 'sem_concordancia' if max(supports)<2 else 'supressao_ou_prioridade')
        fusion.append({'key':key,'stage':stage,'methods':sorted(set(owners[candidates].tolist())),
                       'maximum_support':max(supports,default=0)})
    sizes=np.array([r['box'][2:] for r in reference.values()])
    summary={'small_occurrences':len(reference),'by_video':dict(Counter(r['video_id'] for r in reference.values())),
      'size_quantiles_width_height':np.quantile(sizes,[0,.5,1],axis=0).tolist(),
      'stages':{f:dict(Counter(r['stage'] for r in details if r['family']==f)) for f in FAMILIES},
      'fusion':dict(Counter(r['stage'] for r in fusion)), 'training':training,
      'scope':'41 occurrences in the existing development panel, not unique individuals or new test data. Earliest failing stage; no thresholds or models changed.'}
    write(DEST/'summary.json',summary);write(DEST/'cases.json',details);write(DEST/'fusion.json',fusion)
    # Every small annotation gets a panel: no cherry-picking of favorable examples.
    entries=list(reference.items())
    for page,start in enumerate(range(0,len(entries),12),1):
        canvas=Image.new('RGB',(1200,940),'white');draw=ImageDraw.Draw(canvas)
        for slot,(key,ann) in enumerate(entries[start:start+12]):
            source=next(s for s in sources if (s['video_id'],s['frame'])==(ann['video_id'],ann['frame']))
            if digest(source['image'])!=source['image_sha256']:raise ValueError('image source changed')
            inputs[source['image']]=source['image_sha256']
            picture=cv2.imdecode(np.frombuffer(Path(source['image']).read_bytes(),np.uint8),cv2.IMREAD_COLOR)
            x,y,w,h=ann['box'];cx,cy=x+w/2,y+h/2
            left=max(0,int(cx)-35);top=max(0,int(cy)-35);right=min(picture.shape[1],left+70);bottom=min(picture.shape[0],top+70)
            patch=Image.fromarray(cv2.cvtColor(picture[top:bottom,left:right],cv2.COLOR_BGR2RGB)).resize(((right-left)*3,(bottom-top)*3))
            pen=ImageDraw.Draw(patch)
            pen.rectangle([(x-left)*3,(y-top)*3,(x+w-left)*3,(y+h-top)*3],outline='#20ff40',width=2)
            candidate=next(r for r in details if r['key']==key and r['family']=='limiarizacao')
            if candidate['best_box'] is not None:
                bx,by,bw,bh=candidate['best_box']
                pen.rectangle([(bx-left)*3,(by-top)*3,(bx+bw-left)*3,(by+bh-top)*3],outline='#00bfff',width=2)
            col,row=slot%4,slot//4;px,py=col*300,row*310
            draw.text((px+5,py+4),key+'  GT '+f'{w:.1f}x{h:.1f}',fill='black')
            canvas.paste(patch,(px+5,py+24))
            draw.text((px+5,py+242),'Limiar: '+candidate['stage'],fill='black')
            draw.text((px+5,py+262),'IoU '+f"{candidate['raw_iou']:.3f}",fill='black')
        canvas.save(DEST/f'casos_{page}.png')
    for path,expected in inputs.items():
        if digest(path)!=expected:raise ValueError('input modified during diagnosis')
    write(DEST/'provenance.json',{'inputs':inputs,'script_sha256':digest(Path(__file__)),'frozen_artifacts_unchanged':True})
    print(summary)


if __name__=='__main__':diagnose()
