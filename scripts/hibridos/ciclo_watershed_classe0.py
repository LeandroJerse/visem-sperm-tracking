"""Authorized class-0 cycle, participant-separated training and frozen evidence."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import cv2,joblib,numpy as np,sklearn,skimage
from algoritmos.hibridos import watershed_classe0 as algorithm,watershed as native
from algoritmos.hibridos.features import assign,describe
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,sample_data
from scripts.hibridos.executar_rodada import MANIFEST
from scripts.hibridos.versoes import archive_sources
from scripts.limiarizacao.hibrido import read_manifest
from scripts.analise.metricas_classe0 import evaluated_row,summarize,metric,reconstruct
from scripts.analise.relatorio_watershed_classe0 import report

BASE=ROOT/'resultados/frame-to-frame/watershed_hibrido'
INDEX=BASE/'ciclo_classe0.json'
DESIGN=ROOT/'analise/plano_watershed_hibrido_classe0.md'
CUTS=(-.5,0.,.5,1.,1.5,2.)
NMS=(.3,.5,.7)


def canonical(c):return json.dumps({k:v for k,v in c.items() if k!='id'},sort_keys=True)
def regime(c):return json.dumps({k:v for k,v in c.items() if k not in ('id','threshold','nms')},sort_keys=True)
def choose(trials):
    ordered=sorted(trials,key=lambda t:(-metric(t['summary'])['f1'],t['id']))
    return ordered[0]['id']


def condition(pool='base',review=False,features='compact',kernel='linear',C=1.,threshold=0.,nms=.5,kind='target'):
    return dict(kind=kind,pool=pool,review=review,options=dict(features=features,kernel=kernel,C=C),threshold=threshold,nms=nms)


from types import SimpleNamespace
from algoritmos.hibridos import learning
from algoritmos.hibridos.treinamento import training_record
recovery=SimpleNamespace(train=native.train,load_model=native.load_model,predict=native.predict,
    predict_record=lambda r,m:learning.predict_record(r,m,m['threshold']),
    propose=lambda image,config:(native.generate_candidates(image,config),{'origin':None}))

class Context:
    def __init__(self):
        self.previous=BASE/'round0/batch__20261005T192917175282Z'
        p0=read(self.previous/'plano.json');self.sources=p0['sources'];self.inputs={}
        _,samples=read_manifest(MANIFEST);self.train=[s for s in samples if s['split']=='train'];self.external=[s for s in samples if s['split']=='validation']
        assert len(self.train)==133 and len(self.external)==45
        assert not {s['group_id'] for s in self.train}&{s['group_id'] for s in self.external}
        self.lookup={(s['video_id'],s['frame']):s for s in samples}
        for path,h in self.sources.items():assert digest(path)==h
        meta=read(ROOT/'algoritmos/hibridos/modelos/watershed/round0/batch__20261005T192917175282Z/model.json')
        self.old_base_config={'config':p0['config'],'options':meta['options'],'threshold':meta['threshold']}
        self.records={};self.configs={};cache_dir=BASE/'cache_classe0'/stamp();cache_dir.mkdir(parents=True)
        save(cache_dir/'plano.json',{'sources':self.sources,'baseline':p0['config'],'pools':[['base',.75,120],['seed50',.5,120],['area60',.75,60],['seed50_area60',.5,60]],'design':str(DESIGN.relative_to(ROOT)),'design_sha256':digest(DESIGN),'code':{p.relative_to(ROOT).as_posix():digest(p) for p in (ROOT/'algoritmos/hibridos').glob('*.py')}})
        for pool,seed,area in [('base',.75,120),('seed50',.5,120),('area60',.75,60),('seed50_area60',.5,60)]:
            config=deepcopy(p0['config']);config['classic']['parametros']['watershed']['fracao_semente']=seed
            config['classic']['parametros']['watershed']['segmentacao']['area_minima']=area
            if pool!='base':
                config['id']=pool;config['classic']['id']=pool
                config['classic'].pop('parametros_sha256',None);config['classic'].pop('origens',None)
            self.configs[pool]=config;records=[]
            for i,sample in enumerate(self.train):
                image,ann=sample_data(sample);boxes=native.generate_candidates(image,config)
                records.append(training_record(image,boxes,ann,sample))
                if i%30==0:print('WATERSHED EXTRACT',pool,i,flush=True)
            self.records[pool]=records;path=cache_dir/(pool+'.joblib');joblib.dump(records,path)
            self.inputs[str(path.relative_to(ROOT))]=digest(path)
        save(cache_dir/'manifesto.json',{'sources':self.sources,'configs':self.configs,'inputs':self.inputs})
        self.groups=sorted({r['group'] for r in self.records['base']});self.models={};self.scores={};self.predictions={};self.fits=0;self.external_cache={}
        assert len(self.groups)==9

    def fit(self,c,groups):
        key=(regime(c),tuple(sorted(groups)))
        if key not in self.models:
            records=[r for r in self.records[c['pool']] if r['group'] in groups]
            if not records or set(groups)!=set(r['group'] for r in records):raise ValueError('training subset mismatch')
            if c['kind']=='control':
                item=self.old_base_config;model=recovery.train(records,item['options'],item['config'],item['threshold'])
            else:model=algorithm.train(records,c['options'],self.configs[c['pool']],c['threshold'],c['nms'],c['review'])
            self.models[key]=model;self.fits+=1
            if self.fits>450:raise ValueError('fit budget exceeded')
            print(f'CLASS0 FIT {self.fits}/450 groups={len(groups)} {c["kind"]}/{c["options"]}',flush=True)
        model=dict(self.models[key])
        if c['kind']!='control':model.update(threshold=c['threshold'],nms=c['nms'])
        return model,key

    def evaluate(self,c,groups,validation):
        if set(groups)&set(validation):raise ValueError('participant leakage')
        model,key=self.fit(c,groups);rows=[]
        for r in self.records[c['pool']]:
            if r['group'] not in validation:continue
            sample=(r['video_id'],r['frame']);cache_key=(key,sample,c['threshold'],c['nms'])
            if cache_key not in self.predictions:
                if c['kind']=='control':pred=recovery.predict_record(r,model)
                else:
                    score_key=(key,sample)
                    if score_key not in self.scores:self.scores[score_key]=model['acceptance'].decision_function(r['features'][:,:model['dimensions']]) if len(r['features']) else np.empty(0)
                    pred=algorithm.predict_record(r,model,scores=self.scores[score_key])
                self.predictions[cache_key]=evaluated_row(r,pred[0],pred[1])
            rows.append(self.predictions[cache_key])
        return rows

    def logo(self,c,available=None):
        available=self.groups if available is None else available
        return [r for held in available for r in self.evaluate(c,[g for g in available if g!=held],[held])]

    def external_rows(self,c):
        model,_=self.fit(c,self.groups);rows=[]
        for sample in self.external:
            key=(c['pool'],sample['video_id'],sample['frame'])
            if key not in self.external_cache:
                image,anns=sample_data(sample);boxes,detail=recovery.propose(image,self.configs[c['pool']])
                self.external_cache[key]={'boxes':boxes,'features':describe(image,boxes),'origin':detail['origin'],'annotations':anns,**sample}
            r=self.external_cache[key]
            pred=recovery.predict_record(r,model) if c['kind']=='control' else algorithm.predict_record(r,model)
            rows.append(evaluated_row(r,pred[0],pred[1]))
        return rows


def make_images(directory,trials,predictions,context):
    from scripts.analise.imagens_watershed_classe0 import generate
    return generate(directory,context.lookup)


def finish_round(number,candidates,ctx,cycle,nested=False):
    unique={}
    for c in candidates:unique.setdefault(canonical(c),deepcopy(c))
    items=[dict(c,id=f'r{number}c{i:02d}') for i,c in enumerate(unique.values(),1)]
    directory=BASE/f'round{number}'/stamp();directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos/hibridos','scripts/analise','scripts/hibridos') for p in (ROOT/folder).glob('*.py')}
    plan={'cycle':'classe0','round':number,'conditions':items,'proposal_configs':ctx.configs,'sources':ctx.sources,'inputs':ctx.inputs,'code':code,'design':str(DESIGN.relative_to(ROOT)),'design_sha256':digest(DESIGN),'archives':archive_sources(code,'watershed','classe0',directory.name),'train_groups':ctx.groups}
    save(directory/'plano.json',plan);save(directory/'execucao.json',{'status':'training'});cycle['rounds'][str(number)]=str(directory.relative_to(ROOT));save(INDEX,cycle)
    predictions={};trials=[];start_fits=ctx.fits
    for c in items:
        rows=ctx.logo(c);predictions[c['id']]=rows;summary=summarize(rows);save(directory/f'predicoes_oof_{c["id"]}.json',rows)
        assert summarize(reconstruct(read(directory/f'predicoes_oof_{c["id"]}.json')))==summary
        trials.append({'id':c['id'],'condition':c,'summary':summary})
        print(f'ROUND{number} {c["id"]} F1={metric(summary)["f1"]:.6f}',flush=True)
    selected=choose(trials);winner=next(c for c in items if c['id']==selected);sections=[{'title':'LOGO por participante — treino','description':'133 quadros de nove participantes; a configuração é escolhida pelo F1 da classe 0.','results':trials}]
    fold_choices=[]
    if nested:
        outer=[]
        for held in ctx.groups:
            available=[g for g in ctx.groups if g!=held]
            inner=[{'id':c['id'],'summary':summarize(ctx.logo(c,available))} for c in items]
            decision=choose(inner);chosen=next(c for c in items if c['id']==decision)
            outer.extend(ctx.evaluate(chosen,available,[held]));fold_choices.append({'held_out':held,'selected':decision})
            print('NESTED held='+held+' choice='+decision,flush=True)
        save(directory/'predicoes_aninhadas.json',outer);save(directory/'selecao_interna.json',{'folds':fold_choices,'summary':summarize(outer),'final_selected':selected})
        sections.append({'title':'Regra aninhada da grade final','description':'Shortlist exploratória anterior: esta avaliação não elimina exposição à escolha de propostas/atributos.','results':[{'id':'aninhada','summary':summarize(outer)}]})
    external=[]
    for c in (items[0],winner) if winner['id']!=items[0]['id'] else (items[0],):
        rows=ctx.external_rows(c);save(directory/f'predicoes_externo_{c["id"]}.json',rows);external.append({'id':c['id'],'summary':summarize(rows)})
    sections.append({'title':'Painel externo descritivo','description':'45 quadros historicamente observados de 12/30/47. Não utilizado na escolha.','results':external})
    result={'title':f'Watershed classe 0 | round{number}','sections':sections,'selected':selected,'conditions':items,'trials':trials,'fold_choices':fold_choices,
            'decision_text':f'Escolha interna: {selected}. Objetivo F1 classe 0. Nenhuma escolha pelo painel externo.',
            'notes':[f'Ajustes novos nesta etapa: {ctx.fits-start_fits}; acumulados no ciclo: {ctx.fits}. Cache de modelos/escores por subconjunto de participantes.',
                     'Detector binário emite somente classe 0. Classes 1/2 continuam na referência e seus erros são relatados. Controle histórico é multiclasse.',
                     'PDF e imagens derivam das predições salvas. Imagens completas do controle/três melhores; demais condições têm exemplos por participante.',
                     'Dados já observados em experimentos anteriores; não alegar teste inédito nem significância estatística.'],
            'participant_result':next(t['summary'] for t in trials if t['id']==selected)}
    save(directory/'resumo.json',result);report(directory);make_images(directory,trials,predictions,ctx)
    for p,h in {**ctx.sources,**{str(ROOT/p):h for p,h in ctx.inputs.items()},**{str(ROOT/p):h for p,h in code.items()}}.items():assert digest(p)==h
    save(directory/'verificacao.json',{'originals_unchanged':True,'predictions_reconstructed':True,'fits_total':ctx.fits,'images_verified':True})
    save(directory/'execucao.json',{'status':'completed','fits_total':ctx.fits});print(f'ROUND{number} COMPLETE {directory}',flush=True)
    return result


def run():
    if INDEX.exists():raise FileExistsError('Cycle already started; inspect before resuming')
    cv2.setNumThreads(1);ctx=Context();cycle={'cycle':'classe0','rounds':{},'status':'running'}
    control=condition(kind='control',**ctx.old_base_config['options'],threshold=ctx.old_base_config['threshold']);binary=condition()
    r1=finish_round(1,[control,binary],ctx,cycle)
    r2=finish_round(2,[control,*[condition(pool=p) for p in ctx.configs]],ctx,cycle)
    target2=max((t for t in r2['trials'] if t['condition']['kind']=='target'),key=lambda t:metric(t['summary'])['f1'])['condition']
    grid=[{**target2,'options':{'features':f,'kernel':k,'C':c}} for f in ('compact','hog') for k in ('linear','rbf') for c in (.1,1.,10.)]
    r3=finish_round(3,[control,*grid],ctx,cycle)
    ordered=sorted((t for t in r3['trials'] if t['condition']['kind']=='target'),key=lambda t:(-metric(t['summary'])['f1'],t['id']))
    final_regimes=[t['condition'] for t in ordered[:3]]
    r4=finish_round(4,[control,*[{**final_regimes[0],'threshold':cut,'nms':nms} for cut in CUTS for nms in NMS]],ctx,cycle)
    r5=finish_round(5,[control,*[{**c,'threshold':cut,'nms':nms} for c in final_regimes for cut in CUTS for nms in NMS]],ctx,cycle,nested=True)
    top=[];seen=set()
    for t in sorted(r5['trials'],key=lambda t:(-metric(t['summary'])['f1'],t['id'])):
        c=t['condition']
        if c['kind']=='target' and regime(c) not in seen:top.append(c);seen.add(regime(c))
        if len(top)==2:break
    models=[];root=ROOT/'algoritmos/hibridos/modelos/watershed/classe0'/stamp()
    for i,c in enumerate([control,*top]):
        model,_=ctx.fit(c,ctx.groups);path=root/f's{i:03d}';path.mkdir(parents=True)
        joblib.dump(model,path/'model.joblib');code={p.relative_to(ROOT).as_posix():digest(p) for p in (ROOT/'algoritmos/hibridos').glob('*.py')}
        save(path/'model.json',{'sha256':digest(path/'model.joblib'),'config':model['config'],'groups':model['groups'],'options':model['options'],'threshold':model['threshold'],'nms':model.get('nms',.5),'counts':model['counts'],'condition':c,'code':code,'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}})
        loaded=recovery.load_model(path) if c['kind']=='control' else algorithm.load_model(path)
        sample=ctx.train[0];image,_=sample_data(sample)
        original=recovery.predict(image,model) if c['kind']=='control' else algorithm.predict(image,model)
        again=recovery.predict(image,loaded) if c['kind']=='control' else algorithm.predict(image,loaded)
        for a,b in zip(original,again):np.testing.assert_array_equal(a,b)
        models.append({'id':f's{i:03d}','condition':c,'model':str(path.relative_to(ROOT)),'sha256':digest(path/'model.joblib')})
    cycle.update(status='rounds_completed',models=models,fits_total=ctx.fits);save(INDEX,cycle)
    print('CYCLE COMPLETE '+str(INDEX),flush=True)


if __name__=='__main__':run()
