"""Authorized independent blobs cycle: rounds0-5, participant LOGO, no final data."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from time import perf_counter
import hashlib
import cv2
import numpy as np
import joblib
import sklearn
import skimage
from algoritmos.hibridos import blobs_escalas as algorithm, blobs as legacy
from algoritmos.hibridos.comum import classic_result
from algoritmos.hibridos.features import describe
from algoritmos.hibridos.learning import predict_record
from algoritmos.hibridos.proposals import overlap
from algoritmos.hibridos.treinamento import training_record,evaluated_row,summarize
from scripts.hibridos.executar_rodada import ROOT,MANIFEST,save,digest
from scripts.hibridos.versoes import archive_sources
from scripts.limiarizacao.hibrido import read_manifest,load_sample

RESULTS=ROOT/'resultados/frame-to-frame/blobs_hibrido'
INDEX=RESULTS/'ciclo_escalas_logo.json'
OLD=ROOT/'algoritmos/hibridos/modelos/blobs/selecao/batch__20261005T225439100380Z/s004'
OLD_INITIAL=RESULTS/'round0/batch__20261005T192905562703Z'
PURPOSES=['Inspecionar SimpleBlob, DoG e LoG e medir o controle antigo com nove folds.',
          'Isolar escala e margem das caixas em grade fatorial.',
          'Isolar polaridade, pré-processamento e sensibilidade do gerador.',
          'Comparar atributos e hiperparâmetros SVM com propostas fixas.',
          'Comparar cortes de aceitação com os mesmos ajustes de fold.',
          'Reproduzir a escolha do round4, sem nova busca.']


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def stamp():return 'batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
def key(data):return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:16]


def logo(records):
    if any(r['split']!='train' for r in records):raise ValueError('training-only LOGO')
    groups=sorted({r['group'] for r in records})
    if len(groups)<2:raise ValueError('at least two groups required')
    for group in groups:yield [g for g in groups if g!=group],[group]


def scores(summary):
    m=summary['aggregate']['por_grupo']['individuos']
    return {**m,'small_recall':summary['aggregate']['cobertura_por_classe']['2']['recall']}


def dominates(new,old):
    return new['f1']>old['f1'] and new['recall']>=old['recall'] and new['small_recall']>=old['small_recall']


def candidates(number,previous=None,alternatives=None):
    if number==0:
        items=[{'config':dict(family='blobs',backend=b,sigma_min=1.,sigma_max=8.,response=.04,polarity='bright',preprocess='none',scale=1.,margin=2.,max_candidates=192,repeatability=2),
                'options':dict(features='compact',kernel='linear',C=1.),'threshold':0.} for b in ('simpleblob','dog','log')]
    else:
        base={k:deepcopy(previous[k]) for k in ('config','options','threshold')};items=[base]
        if number==1:
            for variant in alternatives or [base]:
                for scale in (.75,1.,1.25):
                    for margin in (2.,6.,10.):
                        x={k:deepcopy(variant[k]) for k in ('config','options','threshold')}
                        x['config'].update(scale=scale,margin=margin);items.append(x)
        elif number==2:
            contrasts=[('polarity','dark'),('preprocess','clahe'),('preprocess','background')]
            contrasts += [('repeatability',1),('repeatability',3)] if base['config']['backend']=='simpleblob' else [('response',.02),('response',.08)]
            for k,v in contrasts:
                x=deepcopy(base);x['config'][k]=v;items.append(x)
        elif number==3:
            for features,kernel,c in [('compact','linear',.1),('compact','linear',10.),('compact','rbf',1.),('hog','linear',1.),('hog','rbf',1.)]:
                x=deepcopy(base);x['options']=dict(features=features,kernel=kernel,C=c);items.append(x)
        elif number==4:
            for cut in (-.5,0.,.5,1.,1.5):
                x=deepcopy(base);x['threshold']=cut;items.append(x)
    unique={}
    for x in items:unique.setdefault(key(x),x)
    return [{**x,'id':f'r{number}c{i:02d}'} for i,x in enumerate(unique.values(),1)]


def preflight():
    _,samples=read_manifest(MANIFEST)
    train=[s for s in samples if s['split']=='train'];panel=[s for s in samples if s['split']=='validation']
    assert len(train)==133 and len(panel)==45 and len(samples)==178
    assert not {s['group_id'] for s in train}&{s['group_id'] for s in panel}
    assert len({s['group_id'] for s in train})==9
    source=read(OLD_INITIAL/'plano.json')['sources']
    for p,h in source.items():
        if digest(p)!=h:raise ValueError('original changed: '+p)
    legacy.load_model(OLD)
    return train,panel,source


def sample_data(sample):
    image,anns,_=load_sample(sample)
    return image,np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in anns],float).reshape(-1,5)


def records(config,samples,cache,old=False):
    path=cache/(key(config)+'.joblib')
    if path.exists():return joblib.load(path)
    output=[]
    for i,sample in enumerate(samples):
        image,anns=sample_data(sample);start=perf_counter()
        if old:
            boxes=legacy.generate_candidates(image,config);detail={'unlimited_boxes':boxes,'generated':len(boxes),'capped':0}
        else:boxes,detail=algorithm.propose(image,config)
        row=training_record(image,boxes,anns,sample);row['detail']=detail;row['seconds']=perf_counter()-start;output.append(row)
        if i%45==0:print(f"extract {config.get('backend','legacy')} {i}/133",flush=True)
    joblib.dump(output,path,compress=3)
    return output


def coverage(boxes,annotations):
    if not len(boxes):return np.zeros(len(annotations),bool)
    return (overlap(boxes,annotations[:,1:])>=.5).any(axis=0)


def trace(record,model,cut,final_boxes,final_labels):
    boxes=record['boxes'];ann=record['annotations'];features=record['features'][:,:model['dimensions']]
    accepted=model['acceptance'].decision_function(features)>=cut if len(features) else np.zeros(0,bool)
    labels=model['classification'].predict(features[accepted]) if accepted.any() else np.empty(0,int)
    stages={'unlimited':record['detail']['unlimited_boxes'],'proposal':boxes,'acceptance':boxes[accepted],
            'classification':boxes[accepted][np.isin(labels,(0,2))], 'nms':final_boxes[np.isin(final_labels,(0,2))]}
    result={}
    for stage,b in stages.items():
        hits=coverage(b,ann)
        result[stage]={str(c):int(np.sum(hits&(ann[:,0]==c))) for c in (0,2)}
    result['annotations']={str(c):int(np.sum(ann[:,0]==c)) for c in (0,2)}
    centers=boxes[:,:2]+boxes[:,2:]/2
    centered=((centers[:,None]>=ann[None,:,1:3])&(centers[:,None]<=ann[None,:,1:3]+ann[None,:,3:5])).all(axis=2).any(axis=0) if len(boxes) else np.zeros(len(ann),bool)
    result['center_inside']={str(c):int(np.sum(centered&(ann[:,0]==c))) for c in (0,2)}
    result['generated']=record['detail']['generated'];result['capped']=record['detail']['capped'];result['candidates']=len(boxes)
    result['labels']={str(c):int(np.sum(record['labels']==c)) for c in (-1,0,1,2,3)}
    return result


def aggregate_trace(rows):
    result={}
    for row in rows:
        for k,v in row.items():
            if isinstance(v,dict):
                dest=result.setdefault(k,{})
                for label,n in v.items():dest[label]=dest.get(label,0)+n
            else:result[k]=result.get(k,0)+v
    return result


def cross_validate(data,item,cache,old=False,force=False):
    # Scores/predictions are cached only with identical generator, options, inputs and frozen source snapshot.
    path=cache/('folds_'+key({'config':item['config'],'options':item['options']})+'.joblib')
    module=legacy if old else algorithm
    if path.exists() and not force:fold_data=joblib.load(path)
    else:
        fold_data=[]
        for train_groups,valid_groups in logo(data):
            model=module.train([r for r in data if r['group'] in train_groups],item['options'],item['config'],0.)
            fold_data.append((valid_groups[0],model))
            print(f"LOGO {item['id']} held-out {valid_groups[0]} counts={model['counts']}",flush=True)
        joblib.dump(fold_data,path,compress=3)
    output=[];traces=[];folds=[]
    for group,model in fold_data:
        folds.append({'validation':[group],'train':model['groups'],'counts':model['counts'],'missing_classes':model['missing_classes'],
                      'classifier':type(model['classification']).__name__})
        assert group not in model['groups']
        for r in data:
            if r['group']!=group:continue
            boxes,labels,_=predict_record(r,model,item['threshold'])
            output.append(evaluated_row(r,boxes,labels));traces.append(trace(r,model,item['threshold'],boxes,labels))
    assert len(output)==133
    return output,folds,aggregate_trace(traces)


def audit(rows):
    return summarize([evaluated_row({**r,'annotations':np.array(r['annotations']).reshape(-1,5)},np.array(r['boxes']).reshape(-1,4),r['labels']) for r in rows])


def controls(index,train,panel):
    directory=ROOT/index['control_directory'];directory.mkdir(parents=True,exist_ok=True)
    if (directory/'resumo.json').exists():return read(directory/'resumo.json')
    old=legacy.load_model(OLD);item={k:old[k] for k in ('config','options','threshold')};item['id']='antigo_s004'
    data=records(item['config'],train,ROOT/index['cache'],old=True)
    rows,folds,traces=cross_validate(data,item,ROOT/index['cache'],old=True)
    save(directory/'predicoes_oof_antigo.json',rows)
    result={'train':[{'id':item['id'],**summarize(rows)}],'external':[],'legacy_folds':folds,'legacy_trace':traces}
    for name,samples in [('train',train),('external',panel)]:
        if name=='external':
            rows=[]
            for s in samples:
                image,anns=sample_data(s);b,l,_=legacy.predict(image,old);rows.append(evaluated_row({**s,'annotations':anns},b,l))
            save(directory/'predicoes_externas_antigo.json',rows);result[name].append({'id':item['id'],**summarize(rows)})
        for classic in read(OLD_INITIAL/'plano.json')['controls']:
            rows=[]
            for s in samples:
                image,anns=sample_data(s);native=classic_result(image,{'family':'blobs','classic':classic},'blobs')
                boxes=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in native.deteccoes],float).reshape(-1,4)
                rows.append(evaluated_row({**s,'annotations':anns},boxes,[d.classe for d in native.deteccoes]))
            save(directory/f"predicoes_{name}_{classic['id']}.json",rows)
            assert audit(read(directory/f"predicoes_{name}_{classic['id']}.json"))==summarize(rows)
            result[name].append({'id':classic['id'],**summarize(rows)})
            print(f"control {name} {classic['id']} F1={scores(result[name][-1])['f1']:.4f}",flush=True)
    save(directory/'resumo.json',result);return result


def run(number,index,train,panel,refs):
    previous=read(ROOT/index['completed'][str(number-1)]/'resumo.json') if number else None
    items=candidates(number,previous['selected'] if previous else None,previous['candidates'] if number==1 else None)
    if str(number) not in index['batches']:
        directory=RESULTS/f'round{number}'/stamp();directory.mkdir(parents=True)
        index['batches'][str(number)]=str(directory.relative_to(ROOT));save(INDEX,index)
    directory=ROOT/index['batches'][str(number)];model_dir=ROOT/'algoritmos/hibridos/modelos/blobs'/f'round{number}'/directory.name
    model_dir.mkdir(parents=True,exist_ok=True)
    plan={'cycle':'escalas_logo','round':f'round{number}','hypothesis':PURPOSES[number],'candidates':items,
          'previous':index['completed'].get(str(number-1)),'code':index['code'],'sources':index['sources'],
          'folds':'Leave one training participant out; nine folds; adaptive reuse, not nested CV',
          'budget':{'conditions':len(items),'oof_frames_each':133,'external_selected_only':45},
          'decision':'max pooled individual OOF F1; ties retain first; replacement additionally requires recall and small recall non-decrease',
          'controls':index['control_directory'],'code_archives':index['archives'],'amendments':index.get('amendments',[]),
          'exposure':'historically observed training and external panel; selection/final videos excluded',
          'sample_manifest':str(MANIFEST.relative_to(ROOT)),'sample_manifest_sha256':digest(MANIFEST)}
    if (directory/'plano.json').exists():assert read(directory/'plano.json')==plan
    else:save(directory/'plano.json',plan)
    state={'status':'running','cycle':'escalas_logo','model':str(model_dir.relative_to(ROOT))};save(directory/'execucao.json',state)
    trials=[]
    for item in items:
        data=records(item['config'],train,ROOT/index['cache'])
        rows,folds,trace_data=cross_validate(data,item,ROOT/index['cache'],force=number==5)
        target=directory/f"predicoes_oof_{item['id']}.json";save(target,rows);summary=summarize(rows);assert audit(read(target))==summary
        trial={**item,'oof':summary,'folds':folds,'trace':trace_data,'extraction_seconds':sum(r['seconds'] for r in data)}
        trials.append(trial);save(directory/'selecao_interna.json',trials)
        print(f"round{number} {item['id']} {item['config']['backend']} F1={scores(summary)['f1']:.6f} small={scores(summary)['small_recall']:.4f}",flush=True)
    selected=max(trials,key=lambda r:scores(r['oof'])['f1'])
    if previous:assert scores(trials[0]['oof'])==scores(previous['selected']['oof'])
    data=records(selected['config'],train,ROOT/index['cache'])
    model=algorithm.train(data,selected['options'],selected['config'],selected['threshold'])
    joblib.dump(model,model_dir/'model.joblib')
    save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),'config':model['config'],'groups':model['groups'],
         'code':index['code'],'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__},
         'inference_module':'algoritmos.hibridos.blobs_escalas','cycle':'escalas_logo','options':model['options'],'threshold':model['threshold']})
    loaded=algorithm.load_model(model_dir);external=[];traces=[];seconds=0.
    for i,sample in enumerate(panel):
        image,anns=sample_data(sample);start=perf_counter();boxes,detail=algorithm.propose(image,loaded['config']);record={'boxes':boxes,'features':describe(image,boxes),'annotations':anns,'detail':detail,'labels':np.empty(0,int)}
        b,l,_=predict_record(record,loaded,loaded['threshold']);seconds+=perf_counter()-start
        direct_b,direct_l,_=algorithm.predict(image,model);np.testing.assert_array_equal(b,direct_b);np.testing.assert_array_equal(l,direct_l)
        external.append(evaluated_row({**sample,'annotations':anns},b,l));traces.append(trace(record,loaded,loaded['threshold'],b,l))
        if i in (0,15,30):
            from scripts.limiarizacao import executar_videos as visual
            ann_rows=[{'classe':int(a[0]),**dict(zip(visual.CAMPOS_CAIXA,map(float,a[1:])))} for a in anns]
            det_rows=[{'classe':int(c),**dict(zip(visual.CAMPOS_CAIXA,map(float,box)))} for box,c in zip(b,l)]
            video={'video_id':sample['video_id'],'quantidade_quadros':sample['frame']+1,'fps':1.}
            # A still JPEG panel has no reliable video time; show its original frame index.
            picture=visual.painel_comparativo(image,ann_rows,det_rows,video,sample['frame'],selected['id'],'imagem de avaliacao',external[-1]['evaluation']['por_grupo']['individuos'],cv2,np)
            cv2.rectangle(picture,(0,0),(picture.shape[1],32),(28,28,28),-1)
            cv2.putText(picture,f"Imagem {sample['video_id']} | quadro {sample['frame']} | painel exploratorio",(10,23),cv2.FONT_HERSHEY_SIMPLEX,.65,(240,240,240),1,cv2.LINE_AA)
            cv2.imwrite(str(directory/f'exemplo_{sample["video_id"]}.jpg'),picture)
    save(directory/'predicoes_SVM.json',external);ext=summarize(external);assert audit(read(directory/'predicoes_SVM.json'))==ext
    if number==5:
        assert external==read(ROOT/index['completed']['4']/'predicoes_SVM.json')
        assert read(directory/f"predicoes_oof_{selected['id']}.json")==read(ROOT/index['completed']['4']/f"predicoes_oof_{previous['selected']['id']}.json")
    eligible={split:{r['id']:dominates(scores(chosen),scores(r)) for r in refs[split]} for split,chosen in [('train',selected['oof']),('external',ext)]}
    result={'cycle':'escalas_logo','round':f'round{number}','selected':selected,'candidates':trials,'external':ext,
            'controls':refs,'previous_external':previous['external'] if previous else None,'eligibility':eligible,
            'replace_eligible_on_current_panels':all(all(v.values()) for v in eligible.values()),
            'external_trace':aggregate_trace(traces),'training_counts':model['counts'],'model':str(model_dir.relative_to(ROOT)),
            'seconds':seconds,'note':'Eligibility on current panels does not approve deployment or erase history; no selection/final videos in this cycle.'}
    save(directory/'resumo.json',result)
    for p,h in index['sources'].items():assert digest(p)==h
    for p,h in index['code'].items():assert digest(ROOT/p)==h,p
    save(directory/'verificacao.json',{'serialized_oof_evaluations':len(trials)*133,'serialized_external_evaluations':45,'model_reloaded_equivalence_frames':45,
                                     'previous_control_reproduced':bool(previous),'round5_exact_reproduction':number==5,'source_hashes_unchanged':True})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_blobs_escalas import report
    report(directory)
    state['status']='completed';save(directory/'execucao.json',state);index['completed'][str(number)]=str(directory.relative_to(ROOT));save(INDEX,index)
    print(f"COMPLETE round{number} OOF={scores(selected['oof'])['f1']:.6f} external={scores(ext)['f1']:.6f} replacement={result['replace_eligible_on_current_panels']}",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--conferir',action='store_true');parser.add_argument('--executar',action='store_true');parser.add_argument('--somente-relatorio',type=Path);args=parser.parse_args();cv2.setNumThreads(1)
    if args.somente_relatorio:
        from scripts.analise.relatorio_blobs_escalas import report
        report(args.somente_relatorio);return
    train,panel,sources=preflight()
    if args.conferir:print(json.dumps({'train':len(train),'panel':len(panel),'groups':sorted({s['group_id'] for s in train}),'rounds':list(range(6))}));return
    if not args.executar:parser.error('choose --conferir or --executar')
    if INDEX.exists():index=read(INDEX)
    else:
        start=stamp();base=RESULTS/'round0'/start;base.mkdir(parents=True)
        paths=[p for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))]
        code={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
        index={'cycle':'escalas_logo','batches':{'0':str(base.relative_to(ROOT))},'completed':{},'sources':sources,'code':code,
               'cache':str((base/'cache').relative_to(ROOT)),'control_directory':str((base/'controles').relative_to(ROOT)),
               'plan':'analise/plano_blobs_escalas_logo.md','plan_sha256':digest(ROOT/'analise/plano_blobs_escalas_logo.md'),
               'archives':archive_sources(code,'blobs','escalas_logo',start)}
        (ROOT/index['cache']).mkdir();save(INDEX,index)
    for p,h in index['code'].items():assert digest(ROOT/p)==h,'frozen code changed '+p
    refs=controls(index,train,panel)
    for number in range(6):
        if str(number) not in index['completed']:run(number,index,train,panel,refs)


if __name__=='__main__':main()
