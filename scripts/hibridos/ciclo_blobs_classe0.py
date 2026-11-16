"""Authorized class-0 cycle, participant-separated training and frozen evidence."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import cv2,joblib,numpy as np,sklearn,skimage
from algoritmos.hibridos import blobs_classe0 as algorithm,blobs_recuperacao as recovery
from algoritmos.hibridos.features import assign,describe
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,sample_data
from scripts.hibridos.executar_rodada import MANIFEST
from scripts.hibridos.versoes import archive_sources
from scripts.limiarizacao.hibrido import read_manifest
from scripts.analise.metricas_classe0 import evaluated_row,summarize,metric,reconstruct
from scripts.analise.relatorio_classe0 import report

BASE=ROOT/'resultados/frame-to-frame/blobs_hibrido'
INDEX=BASE/'ciclo_classe0.json'
DESIGN=ROOT/'analise/plano_blobs_classe0_rounds_videos.md'
CUTS=(-.5,0.,.5,1.,1.5,2.)
NMS=(.3,.5,.7)


def canonical(c):return json.dumps({k:v for k,v in c.items() if k!='id'},sort_keys=True)
def regime(c):return json.dumps({k:v for k,v in c.items() if k not in ('id','threshold','nms')},sort_keys=True)
def choose(trials):
    ordered=sorted(trials,key=lambda t:(-metric(t['summary'])['f1'],t['id']))
    return ordered[0]['id']


def condition(pool='base',review=False,features='hog',kernel='linear',C=1.,threshold=1.5,nms=.5,kind='target'):
    return dict(kind=kind,pool=pool,review=review,options=dict(features=features,kernel=kernel,C=C),threshold=threshold,nms=nms)


class Context:
    def __init__(self):
        zero=ROOT/read(BASE/'ciclo_recuperacao_aninhada.json')['batch'];one=ROOT/read(BASE/'round1_negativos_revisados.json')['batch'];two=ROOT/read(BASE/'round2_cortes_recuperacao.json')['batch']
        self.previous=ROOT/read(BASE/'round5_rbf.json')['batch'];p0=read(zero/'plano.json');self.sources=p0['sources'];self.inputs={}
        _,samples=read_manifest(MANIFEST);self.train=[s for s in samples if s['split']=='train'];self.external=[s for s in samples if s['split']=='validation']
        assert len(self.train)==133 and len(self.external)==45
        assert not {s['group_id'] for s in self.train}&{s['group_id'] for s in self.external}
        self.lookup={(s['video_id'],s['frame']):s for s in self.train}
        for path,h in self.sources.items():assert digest(path)==h
        self.records={};self.configs={};cache_inputs=read(two/'plano.json')['inputs']
        for pool,path,config in [('base',zero/'cache_r0c01.joblib',p0['conditions'][0]['config']),('union',one/'cache_revisado.joblib',p0['conditions'][2]['config'])]:
            h=digest(path);assert h==cache_inputs[str(path.relative_to(ROOT))];self.inputs[str(path.relative_to(ROOT))]=h
            self.records[pool]=[dict(r) for r in joblib.load(path)];self.configs[pool]=deepcopy(config)
        review_dir=self.previous/'revisao_erros';review_path=review_dir/'respostas_recebidas/revisao_5e92dcdd4911.json'
        payload=read(review_path);manifest=read(review_dir/'casos.json')
        from scripts.analise.preparar_revisao_erros_blobs import validate_answers
        assert validate_answers(payload,manifest)==151
        for p in (review_path,review_dir/'casos.json'):self.inputs[str(p.relative_to(ROOT))]=digest(p)
        eligible=defaultdict(list);audit=[];seen=set();images={}
        base_by_key={(r['video_id'],r['frame']):r for r in self.records['base']}
        for case in manifest['cases']:
            answer=payload['answers'][case['id']]
            if answer['object']!='artifact' or answer['issue']=='pending':continue
            key=(case['video'],case['frame']);r=base_by_key[key];box=np.asarray(case['box'],float)
            unique=(key,tuple(box));safe=assign(box[None,:],r['annotations'])[0]==3
            status='accepted' if safe and unique not in seen else 'conflicts_with_annotation' if not safe else 'duplicate'
            audit.append({'case':case['id'],'participant':r['group'],'status':status,'box':box.tolist()})
            if status!='accepted':continue
            seen.add(unique)
            if key not in images:images[key]=sample_data(self.lookup[key])[0]
            eligible[key].append(describe(images[key],box[None,:])[0])
        self.review_audit=audit
        for records in self.records.values():
            for r in records:r['review_negatives']=np.asarray(eligible[(r['video_id'],r['frame'])],float).reshape(-1,308)
        self.groups=sorted({r['group'] for r in self.records['base']});self.models={};self.scores={};self.predictions={};self.fits=0;self.external_cache={}
        self.old_base_config=p0['conditions'][0]

    def fit(self,c,groups):
        key=(regime(c),tuple(sorted(groups)))
        if key not in self.models:
            records=[r for r in self.records[c['pool']] if r['group'] in groups]
            if not records or set(groups)!=set(r['group'] for r in records):raise ValueError('training subset mismatch')
            if c['kind']=='control':
                item=self.old_base_config;model=recovery.train(records,item['options'],item['config'],item['threshold'])
            else:model=algorithm.train(records,c['options'],self.configs[c['pool']],c['threshold'],c['nms'],c['review'])
            self.models[key]=model;self.fits+=1
            if self.fits>330:raise ValueError('fit budget exceeded')
            print(f'CLASS0 FIT {self.fits}/330 groups={len(groups)} {c["kind"]}/{c["options"]}',flush=True)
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
                    if score_key not in self.scores:self.scores[score_key]=model['acceptance'].decision_function(r['features'][:,:model['dimensions']])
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
    from scripts.analise.imagens_round_hibrido import comparison
    top={t['id'] for t in sorted(trials,key=lambda t:-metric(t['summary'])['f1'])[:3]};top.add(trials[0]['id'])
    output=directory/'imagens';output.mkdir();cards=[];images={}
    for trial in trials:
        identity=trial['id'];seen=set()
        for row in predictions[identity]:
            if identity not in top and row['video_id'] in seen:continue
            seen.add(row['video_id']);key=(row['video_id'],row['frame'])
            if key not in images:images[key]=sample_data(context.lookup[key])[0]
            target=output/identity/f'{key[0]}_frame_{key[1]}.png';target.parent.mkdir(exist_ok=True)
            picture=comparison(images[key],row,identity+' | classe 0');ok,png=cv2.imencode('.png',picture);assert ok;target.write_bytes(png.tobytes())
            np.testing.assert_array_equal(cv2.imdecode(np.frombuffer(target.read_bytes(),np.uint8),cv2.IMREAD_COLOR),picture)
            cards.append({'config':identity,'video':str(key[0]),'frame':key[1],'src':target.relative_to(output).as_posix(),'sha256':digest(target)})
    html='''<!doctype html><meta charset="utf-8"><title>Blobs classe 0 — imagens</title><style>body{font:18px system-ui;margin:24px;color:#163449}img{max-width:100%}select,button{font:inherit;padding:8px;margin:5px}</style><h1>Blobs: classe 0</h1><p>Anotações à esquerda, detecções à direita. Controle e três melhores: todos os quadros. Demais condições: primeiro quadro de cada participante. Cores indicam classes, não acerto/erro.</p><select id="config"></select><select id="sample"></select><button id="prev">Anterior</button><button id="next">Próximo</button><p id="info"></p><a id="link" target="_blank"><img id="picture"></a><script>const data=PAYLOAD;const c=document.getElementById('config'),s=document.getElementById('sample');for(const id of [...new Set(data.map(x=>x.config))])c.add(new Option(id,id));function show(){const r=data[Number(s.value)];if(r){document.getElementById('picture').src=r.src;document.getElementById('link').href=r.src;document.getElementById('info').textContent=r.config+' | vídeo '+r.video+' | quadro '+r.frame}}function fill(){s.replaceChildren();data.forEach((r,i)=>{if(r.config===c.value)s.add(new Option(r.video+' / '+r.frame,i))});show()}c.onchange=fill;s.onchange=show;for(const [id,d] of [['prev',-1],['next',1]])document.getElementById(id).onclick=()=>{s.selectedIndex=Math.max(0,Math.min(s.options.length-1,s.selectedIndex+d));show()};fill();</script>'''.replace('PAYLOAD',json.dumps(cards).replace('<','\\u003c'))
    (output/'index.html').write_text(html,encoding='utf-8');save(output/'manifesto.json',{'count':len(cards),'full_configs':sorted(top),'images':cards,'decode_exact':True})


def finish_round(number,candidates,ctx,cycle,nested=False):
    unique={}
    for c in candidates:unique.setdefault(canonical(c),deepcopy(c))
    items=[dict(c,id=f'r{number}c{i:02d}') for i,c in enumerate(unique.values(),1)]
    directory=BASE/f'round{number}'/stamp();directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos/hibridos','scripts/analise','scripts/hibridos') for p in (ROOT/folder).glob('*.py')}
    plan={'cycle':'classe0','round':number,'conditions':items,'sources':ctx.sources,'inputs':ctx.inputs,'code':code,'design':str(DESIGN.relative_to(ROOT)),'design_sha256':digest(DESIGN),'archives':archive_sources(code,'blobs','classe0',directory.name),'train_groups':ctx.groups}
    save(directory/'plano.json',plan);save(directory/'execucao.json',{'status':'training'});cycle['rounds'][str(number)]=str(directory.relative_to(ROOT));save(INDEX,cycle)
    predictions={};trials=[];start_fits=ctx.fits
    for c in items:
        rows=ctx.logo(c);predictions[c['id']]=rows;summary=summarize(rows);save(directory/f'predicoes_oof_{c["id"]}.json',rows)
        assert summarize(reconstruct(read(directory/f'predicoes_oof_{c["id"]}.json')))==summary
        trials.append({'id':c['id'],'condition':c,'summary':summary})
        print(f'ROUND{number} {c["id"]} F1={metric(summary)["f1"]:.6f}',flush=True)
    if number==0:
        old=read(ctx.previous/'predicoes_oof_r5c01.json');assert predictions[items[0]['id']]==reconstruct(old)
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
    result={'title':f'Blobs classe 0 | round{number}','sections':sections,'selected':selected,'conditions':items,'trials':trials,'fold_choices':fold_choices,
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
    review_path=BASE/'revisao_utilizada_classe0.json';save(review_path,ctx.review_audit)
    control=condition(kind='control');binary=condition()
    r0=finish_round(0,[control,binary],ctx,cycle)
    r1=finish_round(1,[control,binary,condition(pool='union')],ctx,cycle)
    target1=max((t for t in r1['trials'] if t['condition']['kind']=='target'),key=lambda t:metric(t['summary'])['f1'])['condition']
    r2=finish_round(2,[control,target1,{**target1,'review':True}],ctx,cycle)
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
    models=[];root=ROOT/'algoritmos/hibridos/modelos/blobs/classe0'/stamp()
    for i,c in enumerate([control,*top]):
        model,_=ctx.fit(c,ctx.groups);path=root/f's{i:03d}';path.mkdir(parents=True)
        joblib.dump(model,path/'model.joblib');code={p.relative_to(ROOT).as_posix():digest(p) for p in (ROOT/'algoritmos/hibridos').glob('*.py')}
        save(path/'model.json',{'sha256':digest(path/'model.joblib'),'config':model['config'],'groups':model['groups'],'code':code,'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}})
        loaded=recovery.load_model(path) if c['kind']=='control' else algorithm.load_model(path)
        sample=ctx.train[0];image,_=sample_data(sample)
        original=recovery.predict(image,model) if c['kind']=='control' else algorithm.predict(image,model)
        again=recovery.predict(image,loaded) if c['kind']=='control' else algorithm.predict(image,loaded)
        for a,b in zip(original,again):np.testing.assert_array_equal(a,b)
        models.append({'id':f's{i:03d}','condition':c,'model':str(path.relative_to(ROOT)),'sha256':digest(path/'model.joblib')})
    cycle.update(status='rounds_completed',models=models,fits_total=ctx.fits);save(INDEX,cycle)
    print('CYCLE COMPLETE '+str(INDEX),flush=True)


if __name__=='__main__':run()
