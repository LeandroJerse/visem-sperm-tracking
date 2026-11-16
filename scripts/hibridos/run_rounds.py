"""Bounded sequential rounds. Hyperparameters selected on grouped training only."""
from pathlib import Path
import argparse
import time
import numpy as np
import joblib

from algoritmos.hibridos.learning import fit_model, predict_record, group_folds
from algoritmos.hibridos.proposals import suppress, overlap
from scripts.analise.avaliacao_deteccao import Objeto
from scripts.hibridos.experiment import (OUT, ROOT, FAMILIES, configurations, extract, write,
    read, digest, code_hashes, evaluation_row, summarize, samples)

THRESHOLDS = (-.5, 0., .5, 1.)


def fit_pipeline(records, options):
    model=fit_model(records,options)
    if not options.get('hard_mining',False):return model
    additions=[]
    for record in records:
        indices=np.flatnonzero(record['labels']==3)
        if not len(indices):continue
        scores=model['acceptance'].decision_function(record['features'][indices,:model['dimensions']])
        hard=indices[np.argsort(-scores,kind='stable')[scores[np.argsort(-scores,kind='stable')]>0][:20]]
        if len(hard):
            additions.append({'group':record['group'],'frame':record['frame'],
                              'features':record['features'][hard],'labels':record['labels'][hard]})
    if additions:model=fit_model(records+additions,options)
    model['mined_background_count']=sum(len(r['labels']) for r in additions)
    return model


def annotations(record):
    return [Objeto(i,int(row[0]),*map(float,row[1:])) for i,row in enumerate(record['annotations'])]


def evaluate(records, model, threshold, *, rejection=True):
    rows = []
    for record in records:
        start = time.perf_counter()
        boxes, labels, scores = predict_record(record,model,threshold,rejection=rejection)
        row = evaluation_row(record,annotations(record),boxes,labels,
                             record['seconds']+time.perf_counter()-start)
        row['scores'] = scores.tolist(); rows.append(row)
    return rows


def f1(summary):
    return summary['aggregate']['por_grupo']['individuos']['f1'] or 0.


def tune(records, options_list, directory, validation_records=None):
    directory.mkdir(parents=True,exist_ok=True)
    training = [r for r in records if r['split'] == 'train']
    assessment = training if validation_records is None else validation_records
    trials = []; best = None
    for number, options in enumerate(options_list):
        collected = {t: [] for t in THRESHOLDS}; counts = []
        start = time.perf_counter()
        for train_groups, validation_groups in group_folds(training):
            train = [r for r in training if r['group'] in train_groups]
            validation = [r for r in assessment if r['group'] in validation_groups]
            model = fit_pipeline(train,options)
            counts.append({'train_groups':train_groups,'validation_groups':validation_groups,
                           'counts':model['counts'],'missing_classes':model['missing_classes'],
                           'validation_frames':len(validation)})
            for threshold in THRESHOLDS:
                collected[threshold].extend(evaluate(validation,model,threshold))
        for threshold, rows in collected.items():
            summary = summarize(rows)
            trial = {'options':options,'threshold':threshold,'cv':summary,'folds':counts,
                     'fit_and_evaluate_seconds':time.perf_counter()-start}
            trials.append(trial)
            if best is None or f1(summary) > f1(best['cv']):
                best = trial
                write(directory/'oof_predictions.json', rows)
        write(directory/'trials.json',trials)
        print(f"tune {directory} {number+1}/{len(options_list)} best={f1(best['cv']):.4f}",flush=True)
    model = fit_pipeline(training,best['options']); model['threshold'] = best['threshold']
    return model,best,trials


def finish_model(directory, config, records, model, best, cache_key):
    import sklearn, skimage, cv2
    directory.mkdir(parents=True,exist_ok=True)
    model['config'] = config
    rows = evaluate([r for r in records if r['split']=='validation'],model,model['threshold'])
    summary = {'family':config['family'],'id':config['id'],'configuration':config,
               'training_counts':model['counts'],'missing_classes':model['missing_classes'],
               'cv':best['cv'],'options':model['options'],'threshold':model['threshold'],
               'cache_key':cache_key, 'mined_background_count':model.get('mined_background_count',0), **summarize(rows)}
    joblib.dump(model,directory/'model.joblib',compress=3)
    write(directory/'model.json',{'sha256':digest(directory/'model.joblib'),'config':config,
                                 'code':code_hashes(),'groups':model['groups'],
                                 'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,
                                             'skimage':skimage.__version__,'opencv':cv2.__version__},
                                 'options':model['options'],'threshold':model['threshold'],
                                 'negative_policy':model['negative_policy']})
    write(directory/'predictions.json', rows); write(directory/'summary.json',summary)
    return summary


def round1():
    directory = OUT/'round1'; directory.mkdir(exist_ok=False)
    options = [{'kernel':'linear','C':1.,'features':'compact'}]
    write(directory/'plan.json',{'configurations':configurations(),'options':options,'thresholds':THRESHOLDS,
          'selection':'F1 de detecção fora do fold, apenas participantes do treino.'})
    results = []; winners = {}
    for config in configurations():
        records,key = extract(config); target=directory/config['family']/config['id']
        model,best,_ = tune(records,options,target)
        summary = finish_model(target,config,records,model,best,key); results.append(summary)
        family = config['family']
        if family not in winners or f1(summary['cv']) > f1(winners[family]['cv']):
            winners[family] = summary
        write(directory/'summary.json',{'round':1,'results':results,'winners':winners})
    return directory


def round2():
    directory = OUT/'round2'; directory.mkdir(exist_ok=False)
    previous = read(OUT/'round1/summary.json')['winners']
    options = ([{'kernel':'linear','C':c,'features':feat} for feat in ('compact','hog') for c in (.1,1.,10.)]
               +[{'kernel':'rbf','C':c,'gamma':gamma,'features':feat}
                 for feat in ('compact','hog') for c in (1.,10.) for gamma in ('scale',.01)])
    write(directory/'plan.json',{'previous_winners':previous,'options':options,'thresholds':THRESHOLDS})
    results=[]; winners={}
    for family, item in previous.items():
        config=item['configuration']; records,key=extract(config); target=directory/family/config['id']
        model,best,_=tune(records,options,target)
        summary=finish_model(target,config,records,model,best,key);results.append(summary);winners[family]=summary
        write(directory/'summary.json',{'round':2,'results':results,'winners':winners})
    return directory


def round3():
    directory=OUT/'round3';directory.mkdir(exist_ok=False)
    previous=read(OUT/'round2/summary.json')['winners']
    entries=samples(); expanded=list(entries)
    for sample in entries:
        if sample['split']!='train': continue
        frame=sample['frame']+50
        extra={**sample,'frame':frame,
               'image':sample['image'].with_name(f"{sample['video_id']}_frame_{frame}.jpg"),
               'annotation':sample['annotation'].with_name(f"{sample['video_id']}_frame_{frame}.txt")}
        if extra['image'].exists() and extra['annotation'].exists(): expanded.append(extra)
    write(directory/'plan.json',{'variants':['half','original','expanded','expanded_mined'],
          'samples':[{k:str(v) for k,v in s.items()} for s in expanded],
          'policy':'Quadros adicionais só dos nove participantes de treino; validação inalterada.'})
    results=[];winners={}
    for family,item in previous.items():
        config=item['configuration']; all_records,key=extract(config,expanded)
        for variant in ('half','original','expanded','expanded_mined'):
            records=[r for r in all_records if r['split']=='validation' or variant.startswith('expanded')
                     or (r['frame']%100==0 and (variant=='original' or r['frame']%200==0))]
            target=directory/family/variant
            assessment=[r for r in all_records if r['split']=='train' and r['frame']%100==0]
            model,best,_=tune(records,[{**item['options'],'hard_mining':variant=='expanded_mined'}],target,assessment)
            summary=finish_model(target,config,records,model,best,key)
            summary['variant']=variant;summary['training_frames']=sum(r['split']=='train' for r in records)
            write(target/'summary.json',summary);results.append(summary)
            if family not in winners or f1(summary['cv'])>f1(winners[family]['cv']): winners[family]=summary
            write(directory/'summary.json',{'round':3,'results':results,'winners':winners})
    return directory


def selected_directory(round_number, family, item):
    return OUT/f'round{round_number}'/family/item.get('variant',item['id'])


def load_records(summary):
    path=OUT/'cache'/summary['cache_key']
    if digest(path/'records.joblib')!=read(path/'complete.json')['sha256']:
        raise ValueError('corrupt record cache')
    records=joblib.load(path/'records.joblib')
    variant=summary.get('variant','expanded')
    return [r for r in records if r['split']=='validation' or variant.startswith('expanded')
            or (r['frame']%100==0 and (variant=='original' or r['frame']%200==0))]


def fuse_rows(predictions, reference_records, priorities, minimum_support, nms):
    maps={family:{(r['video_id'],r['frame']):r for r in rows} for family,rows in predictions.items()}
    common=set.intersection(*(set(m) for m in maps.values()))
    rows=[]
    for record in reference_records:
        key=(record['video_id'],record['frame'])
        if key not in common:continue
        start=time.perf_counter()
        inference_seconds=sum(maps[f][key].get('seconds',0) for f in priorities)
        all_boxes=[];all_labels=[];ranks=[];owners=[]
        for rank,family in enumerate(priorities):
            row=maps[family][key]
            all_boxes.extend(row['boxes']);all_labels.extend(row['labels'])
            ranks.extend([len(priorities)-rank]*len(row['boxes']));owners.extend([rank]*len(row['boxes']))
        boxes=np.array(all_boxes,float).reshape(-1,4);labels=np.array(all_labels,int)
        scores=np.array(ranks,float);owners=np.array(owners,int)
        keep=[]
        for group in ((0,2),(1,)):
            subset=np.flatnonzero(np.isin(labels,group))
            if minimum_support>1 and len(subset):
                intersections=overlap(boxes[subset],boxes[subset])>=.3
                support=np.array([len(set(owners[subset[row]])) for row in intersections])
                subset=subset[support>=minimum_support]
            keep.extend(subset[suppress(boxes[subset],scores[subset],nms)].tolist())
        keep=np.array(sorted(keep),int)
        rows.append(evaluation_row(record,annotations(record),boxes[keep],labels[keep],
                                   inference_seconds+time.perf_counter()-start))
    if not rows:raise ValueError('fusion requires common frames')
    return rows


def ablation_summary(item, rows):
    result={**item,**summarize(rows),'variant':'without_rejection','eligible':False}
    result.pop('cv',None)
    return result


def round4():
    directory=OUT/'round4';directory.mkdir(exist_ok=False)
    previous=read(OUT/'round3/summary.json')['winners']
    write(directory/'plan.json',{'previous_winners':previous,
          'variants':['selected','without_rejection','compact_features'],
          'fusion':'União por prioridade de F1 OOF; supressão IoU 0.5, sem comparar margens de SVMs diferentes.'})
    results=[];winners={};oof_by_family={}
    for family,item in previous.items():
        origin=selected_directory(3,family,item);model=joblib.load(origin/'model.joblib')
        records=load_records(item);validation=[r for r in records if r['split']=='validation']
        for variant in ('selected','without_rejection','compact_features'):
            target=directory/family/variant;target.mkdir(parents=True)
            if variant=='compact_features':
                options={**model['options'],'features':'compact'}
                assessment=[r for r in joblib.load(OUT/'cache'/item['cache_key']/'records.joblib')
                            if r['split']=='train' and r['frame']%100==0]
                current,best,_=tune(records,[options],target,assessment)
            else:
                current=model;best={'cv':item['cv']}
            if variant=='without_rejection':
                # This ablation is diagnostic, never eligible as a trained winner.
                rows=evaluate(validation,current,current['threshold'],rejection=False)
                summary=ablation_summary(item,rows)
                write(target/'predictions.json',rows);write(target/'summary.json',summary)
            else:
                summary=finish_model(target,item['configuration'],records,current,best,item['cache_key'])
                summary['variant']=variant;summary['source_sampling']=item.get('variant')
                summary['training_frames']=item['training_frames'];write(target/'summary.json',summary)
                if variant=='selected':
                    write(target/'oof_predictions.json',read(origin/'oof_predictions.json'))
                if family not in winners or f1(summary['cv'])>f1(winners[family]['cv']):winners[family]=summary
            results.append(summary)
        oof_by_family[family]=read(directory/family/winners[family]['variant']/'oof_predictions.json')
    # Fusion is a distinct diagnostic: three standalone models remain deliverables.
    priorities=sorted(FAMILIES,key=lambda f:-f1(winners[f]['cv']))
    validation_rows={f:read(directory/f/winners[f]['variant']/'predictions.json') for f in FAMILIES}
    reference_records=joblib.load(OUT/'cache'/previous[FAMILIES[0]]['cache_key']/'records.joblib')
    fusion_winner=None
    for support in (1,2,3):
        for nms in (.3,.5):
            fusion_id=f'support{support}_nms{nms}'
            internal=fuse_rows(oof_by_family,[r for r in reference_records if r['split']=='train'],priorities,support,nms)
            rows=fuse_rows(validation_rows,[r for r in reference_records if r['split']=='validation'],priorities,support,nms)
            fusion={'family':'fusao','id':fusion_id,'cv':summarize(internal),**summarize(rows),
                    'priorities':priorities,'minimum_support':support,'nms':nms,
                    'timing_scope':'Sum of recorded component inference times plus measured fusion overhead; not a single end-to-end timed run.'}
            write(directory/'fusao'/fusion_id/'predictions.json',rows)
            write(directory/'fusao'/fusion_id/'summary.json',fusion);results.append(fusion)
            if fusion_winner is None or f1(fusion['cv'])>f1(fusion_winner['cv']):fusion_winner=fusion
    write(directory/'fusion_winner.json',fusion_winner)
    write(directory/'summary.json',{'round':4,'results':results,'winners':winners,
          'analysis':'Fusão é diagnóstico separado; os três modelos individuais permanecem. Sem rejeição é uma ablação, não uma escolha baseada no painel.'})
    return directory


def round5():
    import shutil
    from scripts.hibridos.predict import load_model, predict
    from scripts.limiarizacao.hibrido import load_sample
    directory=OUT/'round5';directory.mkdir(exist_ok=False)
    previous=read(OUT/'round4/summary.json')['winners']
    write(directory/'plan.json',{'frozen':previous,'action':'Verificar modelos congelados, sem novos ajustes no painel.'})
    results=[];winners={};checks=[]
    entries={ (s['video_id'],s['frame']):s for s in samples() if s['split']=='validation'}
    for family,item in previous.items():
        origin=selected_directory(4,family,item);model=load_model(origin)
        target=directory/family;target.mkdir()
        saved=read(origin/'predictions.json');rows=[]
        for old in saved:
            sample=entries[(old['video_id'],old['frame'])];image,ann,_=load_sample(sample)
            start=time.perf_counter();boxes,labels,scores=predict(image,model)
            np.testing.assert_array_equal(boxes,np.array(old['boxes']).reshape(-1,4))
            np.testing.assert_array_equal(labels,old['labels'])
            np.testing.assert_allclose(scores,old['scores'],rtol=1e-10,atol=1e-10)
            row=evaluation_row(sample,ann,boxes,labels,time.perf_counter()-start);row['scores']=scores.tolist()
            if row['evaluation']!=old['evaluation']:raise ValueError('evaluation changed')
            rows.append(row)
        for name in ('model.joblib','model.json','oof_predictions.json'):
            shutil.copy2(origin/name,target/name)
        summary={**item,**summarize(rows),'variant':'frozen'}
        write(target/'predictions.json',rows);write(target/'summary.json',summary)
        results.append(summary);winners[family]=summary
        checks.append({'family':family,'frames_identical':len(rows),'model_sha256':digest(target/'model.joblib')})
    from scripts.analise.estatisticas_hibridos_v2 import paired_difference
    references=read(OUT/'round0/summary.json')['results']
    best_reference=max(references,key=f1)
    comparisons={}
    for item in results:
        own=max([r for r in references if r['family']==item['family']],key=f1)
        counts=lambda r:{g:value['por_grupo']['individuos'] for g,value in r['by_video'].items()}
        comparisons[item['family']]={
            'against_best_classic':{'reference':best_reference['family']+'/'+best_reference['id'],
                                   **paired_difference(counts(item),counts(best_reference))},
            'against_own_classic':{'reference':own['family']+'/'+own['id'],
                                  **paired_difference(counts(item),counts(own))}}
    write(directory/'comparisons.json',comparisons)
    write(directory/'verification.json',checks)
    write(directory/'summary.json',{'round':5,'results':results,'winners':winners,
          'analysis':'Modelos congelados: inferência repetida e predições conferidas após salvar/carregar. Nenhum ajuste nesta rodada; continua sendo validação de desenvolvimento.'})
    return directory


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('round',type=int,choices=[1,2,3,4,5])
    parser.add_argument('--historical',action='store_true')
    args=parser.parse_args()
    if not args.historical:parser.error('Historical combined batch only; not the active independent architecture')
    destination=OUT/f'round{args.round}'
    if destination.exists():raise FileExistsError(destination)
    runner_sha=digest(Path(__file__));start=time.perf_counter()
    try:
        directory=globals()[f'round{args.round}']()
        if args.round==5:
            from scripts.hibridos.freeze_fusion import freeze
            freeze()
        from scripts.analise.relatorio_hibridos_v2 import generate_report
        generate_report(directory)
        write(directory/'execution.json',{'status':'completed','runner_sha256':runner_sha,
              'seconds':time.perf_counter()-start,'summary_sha256':digest(directory/'summary.json'),
              'pdf_sha256':digest(directory/'relatorio.pdf')})
    except Exception as error:
        if destination.exists():write(destination/'execution.json',{'status':'failed','runner_sha256':runner_sha,
          'seconds':time.perf_counter()-start,'error':f'{type(error).__name__}: {error}'})
        raise
