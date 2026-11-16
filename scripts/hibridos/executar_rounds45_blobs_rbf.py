"""Exploratory RBF round4 followed by nested confirmation round5."""
import argparse
from copy import deepcopy
from unittest.mock import patch
import json
import cv2,joblib,numpy as np,sklearn,skimage
from algoritmos.hibridos import blobs_preservacao as algorithm,blobs_recuperacao as recovery
from algoritmos.hibridos.treinamento import evaluated_row,summarize
from scripts.hibridos import treino_blobs_recuperacao as training,selecao_blobs_recuperacao as selection
from scripts.hibridos.cache_ajustes_cortes import CutFitCache
from scripts.hibridos.predicao_preservada_cache import PredictionCache
from scripts.hibridos.executar_round0_blobs_recuperacao import BASE,CURRENT,verify_rows
from scripts.hibridos.executar_round1_blobs_negativos import INDEX as ROUND1
from scripts.hibridos.executar_round2_blobs_cortes import INDEX as ROUND2
from scripts.hibridos.executar_round3_blobs_preservacao import INDEX as ROUND3
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,preflight,sample_data
from scripts.hibridos.versoes import archive_sources


def run(number,retry=False):
    index=BASE/f'round{number}_rbf.json'
    attempts=[]
    if index.exists():
        prior=read(index)
        if not retry or read(ROOT/prior['batch']/'execucao.json')['status']!='failed_verification':
            raise FileExistsError('Round already registered; retry requires a failed verification')
        attempts=prior.get('previous_attempts',[])+[prior['batch']]
    zero=ROOT/read(CURRENT)['batch'];one=ROOT/read(ROUND1)['batch'];two=ROOT/read(ROUND2)['batch'];three=ROOT/read(ROUND3)['batch']
    p0=read(zero/'plano.json');p2=read(two/'plano.json');p3=read(three/'plano.json');s0=read(zero/'resumo.json');s3=read(three/'resumo.json')
    _,panel,sources=preflight();cv2.setNumThreads(1)
    for name,h in p3['code'].items():
        if name.startswith('algoritmos/') or name in ('scripts/hibridos/treino_blobs_recuperacao.py','scripts/hibridos/selecao_blobs_recuperacao.py','scripts/hibridos/cache_ajustes_cortes.py'):
            if digest(ROOT/name)!=h:raise ValueError('implementation changed: '+name)
    paths=[zero/'cache_r0c01.joblib',one/'cache_revisado.joblib']
    for path in paths:assert digest(path)==p2['inputs'][str(path.relative_to(ROOT))]
    base=joblib.load(paths[0]);extra=joblib.load(paths[1]);lookup={(r['video_id'],r['frame']):r for r in base}
    items=[]
    def add(strategy,options,cut):
        c=deepcopy(p0['conditions'][0 if strategy=='base' else 2]);c['id']=f'r{number}c{len(items)+1:02d}';c['config'].update(strategy=strategy,recovery_threshold=cut);c['options']=options;c['mining']['rounds']=0;items.append(c)
    base_options=p0['conditions'][0]['options']
    add('base',deepcopy(base_options),0.)
    if number==4:add('preserve',deepcopy(base_options),1.5)
    for features in ('compact','hog'):
        for cut in (0.,.5,1.):add('preserve',{'features':features,'kernel':'rbf','C':1.},cut)
    four=ROOT/read(BASE/'round4_rbf.json')['batch'] if number==5 else None
    name=stamp();directory=BASE/f'round{number}'/name;directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))}
    plan={'round':f'round{number}','conditions':items,'sources':sources,'code':code,'inputs':{str(p.relative_to(ROOT)):digest(p) for p in paths},'design':'analise/plano_round4_round5_blobs_rbf.md','design_sha256':digest(ROOT/'analise/plano_round4_round5_blobs_rbf.md'),'budget':{'pipeline_fits':38 if number==4 else 135},'archives':archive_sources(code,'blobs',f'round{number}_rbf',name)}
    save(directory/'plano.json',plan);save(index,{'batch':str(directory.relative_to(ROOT)),'previous':str((three if number==4 else four).relative_to(ROOT)),'previous_attempts':attempts})
    state={'status':'training','fits':0};save(directory/'execucao.json',state)
    def progress(count,trace):
        assert count<=plan['budget']['pipeline_fits'];state['fits']=count;save(directory/'execucao.json',state);print(f"ROUND{number} FIT {count}/{plan['budget']['pipeline_fits']}",flush=True)
    cache=CutFitCache(training.fit,progress);prediction_cache=PredictionCache();preserved=[0]
    def fitter(records,options,config,threshold,mining):
        groups=sorted({r['group'] for r in records});base_train=[r for r in base if r['group'] in groups]
        bm,_=cache(base_train,base_options,p0['conditions'][0]['config'],threshold,mining)
        rm=None
        if config['strategy']!='base':
            cfg=deepcopy(config);cfg.pop('strategy');rm,_=cache(records,options,cfg,threshold,mining)
        return {'base':bm,'recovery':rm,'groups':groups,'config':deepcopy(config),'threshold':threshold},{'groups':groups,'rounds':0,'mined':0}
    def evaluate(records,model,threshold):
        rows=[]
        for i,record in enumerate(records):
            br=lookup[(record['video_id'],record['frame'])];pred=prediction_cache.predict(br,record,model)
            if i==0:
                expected=algorithm.predict_records(br,record,model)
                for a,b in zip(pred[:2],expected[:2]):np.testing.assert_array_equal(a,b)
                np.testing.assert_allclose(pred[2],expected[2],rtol=1e-12,atol=1e-12)
            if model['config']['strategy']=='preserve':
                expected=prediction_cache.predict(br,record,{**model,'config':{**model['config'],'strategy':'base'}})
                for a,b in zip(pred,expected):np.testing.assert_array_equal(a[:len(b)],b)
                preserved[0]+=1
            rows.append(evaluated_row(record,pred[0],pred[1]))
        return rows
    records={c['id']:base if c['config']['strategy']=='base' else extra for c in items};groups=sorted({r['group'] for r in base})
    if number==5:
        with patch.object(training,'fit',fitter),patch.object(selection,'evaluate',evaluate):outcome=selection.nested(records,items,'r5c01',315)
        save(directory/'selecao_interna.json',outcome);save(directory/'predicoes_aninhadas.json',outcome['outer_predictions']);verify_rows(read(directory/'predicoes_aninhadas.json'),outcome['outer'])
    trials=[]
    for c in items:
        rows=[]
        for held in groups:
            fitting=[r for r in records[c['id']] if r['group']!=held];valid=[r for r in records[c['id']] if r['group']==held]
            model,_=fitter(fitting,c['options'],c['config'],c['threshold'],c['mining']);rows.extend(evaluate(valid,model,c['threshold']))
        summary=summarize(rows);save(directory/f"predicoes_oof_{c['id']}.json",rows);verify_rows(read(directory/f"predicoes_oof_{c['id']}.json"),summary);trials.append({'id':c['id'],'summary':summary})
    if number==4:
        assert trials[0]['summary']==s3['internal'][0]['summary'];assert trials[1]['summary']==s3['internal'][4]['summary']
        decision=selection.decide([selection.metric_row(t['id'],t['summary']) for t in trials],'r4c01')
        nested=None;choices=[]
    else:
        assert [t['summary'] for t in trials]==[t['summary'] for t in outcome['final_trials']]
        old=read(four/'resumo.json')['internal'];assert [t['summary'] for t in trials]==[old[i]['summary'] for i in (0,2,3,4,5,6,7)]
        decision=outcome['final_decision'];nested=outcome['outer'];choices=[{'held_out':f['held_out'],'selected':f['decision']['selected']} for f in outcome['folds']]
    # Persist each complete RBF once in round4, then reuse it in round5.
    complete={};versions={'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}
    model_root=ROOT/'algoritmos/hibridos/modelos/blobs'/f'round{number}'/name
    if number==4:
        for features in ('compact','hog'):
            c=next(c for c in items if c['options']['kernel']=='rbf' and c['options']['features']==features)
            cfg=deepcopy(c['config']);cfg.pop('strategy');model,_=cache(extra,c['options'],cfg,c['threshold'],c['mining'])
            dest=model_root/f'completo_{features}';dest.mkdir(parents=True);joblib.dump(model,dest/'model.joblib');save(dest/'model.json',{'sha256':digest(dest/'model.joblib'),'config':model['config'],'groups':model['groups'],'code':code,'versions':versions})
            complete[features]=str(dest.relative_to(ROOT))
        save(directory/'modelos_completos.json',complete)
    else:complete=read(four/'modelos_completos.json')
    external=[]
    for identifier in dict.fromkeys([items[0]['id'],decision['selected']]):
        c=next(c for c in items if c['id']==identifier);bm=recovery.load_model(ROOT/s0['external'][0]['model']);rm=None
        if c['config']['strategy']!='base':
            origin=ROOT/complete[c['options']['features']] if c['options']['kernel']=='rbf' else ROOT/'algoritmos/hibridos/modelos/blobs/round1'/one.name/'r1c01'
            rm=recovery.load_model(origin);rm=dict(rm);rm['config']=deepcopy(c['config']);rm['config'].pop('strategy')
        model={'base':bm,'recovery':rm,'config':deepcopy(c['config']),'groups':bm['groups'],'threshold':c['threshold']}
        dest=model_root/identifier;dest.mkdir(parents=True);joblib.dump(model,dest/'model.joblib');save(dest/'model.json',{'sha256':digest(dest/'model.joblib'),'config':model['config'],'groups':model['groups'],'code':code,'versions':versions,'inference_module':'algoritmos.hibridos.blobs_preservacao'})
        loaded=algorithm.load_model(dest);rows=[]
        for sample in panel:
            image,anns=sample_data(sample);pred=algorithm.predict(image,loaded)
            for a,b in zip(pred,algorithm.predict(image,model)):np.testing.assert_array_equal(a,b)
            rows.append(evaluated_row({**sample,'annotations':anns},pred[0],pred[1]))
        summary=summarize(rows);save(directory/f'predicoes_{identifier}.json',rows);verify_rows(read(directory/f'predicoes_{identifier}.json'),summary)
        if identifier==items[0]['id']:assert rows==read(zero/'predicoes_r0c01.json')
        external.append({'id':identifier,**summary})
    advance=False
    if number==5 and decision['selected']!=items[0]['id']:
        def no_loss(a,b):
            x=selection.metric_row('a',a);y=selection.metric_row('b',b)
            return all(x[k]>=y[k] for k in ('f1','recall','small_recall'))
        advance=no_loss(nested,trials[0]['summary']) and no_loss(external[-1],external[0])
    summary={'round':f'round{number}','conditions':items,'internal':trials,'nested':nested,'decision':decision,'fold_choices':choices,'external':external,'classics':s0['classics'],'fits':cache.actual_fits,'preserved_checks':preserved[0],'advance_to_videos':advance,'promoted':False}
    save(directory/'resumo.json',summary)
    for path,h in sources.items():assert digest(path)==h
    for path,h in code.items():assert digest(ROOT/path)==h
    for path,h in plan['inputs'].items():assert digest(ROOT/path)==h
    save(directory/'verificacao.json',{'controls_exact':True,'round4_replication':number==5,'source_hashes_unchanged':True,'oof_frames':133*(len(items)+(number==5)),'external_frames':45*len(external),'preserved_checks':preserved[0],'fits':cache.actual_fits})
    state['status']='report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_rounds45_blobs_rbf import report
    report(directory);state['status']='images_pending';save(directory/'execucao.json',state)
    from scripts.analise.imagens_round_hibrido import generate
    generate(directory);state['status']='completed';save(directory/'execucao.json',state);print('COMPLETE '+str(directory),flush=True)
    return directory


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--round',type=int,choices=[4,5]);parser.add_argument('--nova-tentativa',action='store_true');parser.add_argument('--somente-relatorio');args=parser.parse_args()
    if args.round:run(args.round,args.nova_tentativa)
    elif args.somente_relatorio:
        from scripts.analise.relatorio_rounds45_blobs_rbf import report
        report(args.somente_relatorio)
    else:parser.error('choose round or report')
