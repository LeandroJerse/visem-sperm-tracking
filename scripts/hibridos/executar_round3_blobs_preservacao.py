"""Nested paired trial of joint recovery versus baseline-preserving additions."""
import argparse
from copy import deepcopy
from unittest.mock import patch
import cv2,joblib,numpy as np,sklearn,skimage
from algoritmos.hibridos import blobs_preservacao as algorithm,blobs_recuperacao as recovery
from algoritmos.hibridos.treinamento import evaluated_row,summarize
from scripts.hibridos import treino_blobs_recuperacao as training,selecao_blobs_recuperacao as selection
from scripts.hibridos.cache_ajustes_cortes import CutFitCache
from scripts.hibridos.executar_round0_blobs_recuperacao import BASE,CURRENT,verify_rows
from scripts.hibridos.executar_round1_blobs_negativos import INDEX as ROUND1
from scripts.hibridos.executar_round2_blobs_cortes import INDEX as ROUND2
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,preflight,sample_data
from scripts.hibridos.versoes import archive_sources

INDEX=BASE/'round3_preservacao_base.json'


def run():
    if INDEX.exists():raise FileExistsError('Round already registered')
    zero=ROOT/read(CURRENT)['batch'];one=ROOT/read(ROUND1)['batch'];two=ROOT/read(ROUND2)['batch']
    p0=read(zero/'plano.json');p2=read(two/'plano.json');s0=read(zero/'resumo.json');s2=read(two/'resumo.json')
    _,panel,sources=preflight();cv2.setNumThreads(1)
    for name,h in p2['code'].items():
        if name.startswith('algoritmos/') or name in ('scripts/hibridos/treino_blobs_recuperacao.py','scripts/hibridos/selecao_blobs_recuperacao.py','scripts/hibridos/cache_ajustes_cortes.py'):
            if digest(ROOT/name)!=h:raise ValueError('training implementation changed: '+name)
    paths=[zero/'cache_r0c01.joblib',one/'cache_revisado.joblib']
    for path in paths:
        assert digest(path)==p2['inputs'][str(path.relative_to(ROOT))]
    base=joblib.load(paths[0]);extra=joblib.load(paths[1]);lookup={(r['video_id'],r['frame']):r for r in base}
    items=[]
    for strategy,cuts in [('base',[0.]),('joint',[1.5,3.,6.]),('preserve',[1.5,3.,6.])]:
        for cut in cuts:
            c=deepcopy(p0['conditions'][0 if strategy=='base' else 2]);c['id']=f'r3c{len(items)+1:02d}'
            c['config'].update(strategy=strategy,recovery_threshold=cut);c['mining']['rounds']=0;items.append(c)
    name=stamp();directory=BASE/'round3'/name;directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))}
    plan={'round':'round3','cycle':'recuperacao_aninhada','conditions':items,'sources':sources,'code':code,'inputs':{str(p.relative_to(ROOT)):digest(p) for p in paths+[two/'resumo.json',two/'verificacao.json']},'design':'analise/plano_round3_blobs_preservacao.md','design_sha256':digest(ROOT/'analise/plano_round3_blobs_preservacao.md'),'budget':{'actual_fits':90,'logical_fits':315},'archives':archive_sources(code,'blobs','round3_preservacao',name)}
    save(directory/'plano.json',plan);save(INDEX,{'batch':str(directory.relative_to(ROOT)),'previous':str(two.relative_to(ROOT))})
    state={'status':'training','fits':0};save(directory/'execucao.json',state)
    def progress(count,trace):
        assert count<=90;state['fits']=count;save(directory/'execucao.json',state);print(f'FIT {count}/90',flush=True)
    cache=CutFitCache(training.fit,progress)
    def fitter(records,options,config,threshold,mining):
        groups=sorted({r['group'] for r in records});base_train=[r for r in base if r['group'] in groups]
        bm,_=cache(base_train,options,p0['conditions'][0]['config'],threshold,mining)
        rm=None
        if config['strategy']!='base':
            cfg=deepcopy(config);cfg.pop('strategy');rm,_=cache(records,options,cfg,threshold,mining)
        return {'base':bm,'recovery':rm,'groups':groups,'config':deepcopy(config),'threshold':threshold},{'groups':groups,'rounds':0,'mined':0}
    preserved_checks=[0]
    def evaluate(records,model,threshold):
        rows=[]
        for record in records:
            br=lookup[(record['video_id'],record['frame'])];pred=algorithm.predict_records(br,record,model)
            if model['config']['strategy']=='preserve':
                expected=recovery.predict_record(br,model['base'])
                for a,b in zip(pred,expected):np.testing.assert_array_equal(a[:len(b)],b)
                preserved_checks[0]+=1
            rows.append(evaluated_row(record,pred[0],pred[1]))
        return rows
    records={c['id']:base if c['config']['strategy']=='base' else extra for c in items}
    with patch.object(training,'fit',fitter),patch.object(selection,'evaluate',evaluate):outcome=selection.nested(records,items,'r3c01',315)
    save(directory/'selecao_interna.json',outcome);save(directory/'predicoes_aninhadas.json',outcome['outer_predictions']);verify_rows(read(directory/'predicoes_aninhadas.json'),outcome['outer'])
    groups=sorted({r['group'] for r in base})
    for c,t in zip(items,outcome['final_trials']):
        rows=[]
        for held in groups:
            fitting=[r for r in records[c['id']] if r['group']!=held];valid=[r for r in records[c['id']] if r['group']==held]
            model,_=fitter(fitting,c['options'],c['config'],c['threshold'],c['mining']);rows.extend(evaluate(valid,model,c['threshold']))
        assert summarize(rows)==t['summary'];save(directory/f"predicoes_oof_{c['id']}.json",rows);verify_rows(read(directory/f"predicoes_oof_{c['id']}.json"),t['summary'])
    for new,old in [(0,0),(1,2),(2,3),(3,4)]:assert outcome['final_trials'][new]['summary']==s2['internal'][old]['summary']
    selected=outcome['final_decision']['selected'];external=[];origins={}
    for identifier in dict.fromkeys(['r3c01',selected]):
        c=next(c for c in items if c['id']==identifier)
        base_dir=ROOT/s0['external'][0]['model'];recovery_dir=ROOT/'algoritmos/hibridos/modelos/blobs/round1'/one.name/'r1c01'
        bm=recovery.load_model(base_dir);rm=None
        origins[str(base_dir.relative_to(ROOT))]=digest(base_dir/'model.joblib')
        if c['config']['strategy']!='base':
            rm=recovery.load_model(recovery_dir);rm=dict(rm);rm['config']=deepcopy(c['config']);rm['config'].pop('strategy')
            origins[str(recovery_dir.relative_to(ROOT))]=digest(recovery_dir/'model.joblib')
        model={'base':bm,'recovery':rm,'config':deepcopy(c['config']),'groups':bm['groups'],'threshold':c['threshold']}
        dest=ROOT/'algoritmos/hibridos/modelos/blobs/round3'/name/identifier;dest.mkdir(parents=True)
        joblib.dump(model,dest/'model.joblib');save(dest/'model.json',{'sha256':digest(dest/'model.joblib'),'config':model['config'],'groups':model['groups'],'code':code,'inference_module':'algoritmos.hibridos.blobs_preservacao','versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}})
        loaded=algorithm.load_model(dest);rows=[]
        for sample in panel:
            image,anns=sample_data(sample);pred=algorithm.predict(image,loaded)
            for a,b in zip(pred,algorithm.predict(image,model)):np.testing.assert_array_equal(a,b)
            rows.append(evaluated_row({**sample,'annotations':anns},pred[0],pred[1]))
        summary=summarize(rows);save(directory/f'predicoes_{identifier}.json',rows);verify_rows(read(directory/f'predicoes_{identifier}.json'),summary)
        if identifier=='r3c01':assert rows==read(zero/'predicoes_r0c01.json')
        external.append({'id':identifier,**summary})
    save(directory/'modelos_origem.json',origins)
    summary={'round':'round3','conditions':items,'internal':outcome['final_trials'],'nested':outcome['outer'],'decision':outcome['final_decision'],'fold_choices':[{'held_out':f['held_out'],'selected':f['decision']['selected']} for f in outcome['folds']],'external':external,'classics':s0['classics'],'fits':cache.actual_fits,'preserved_checks':preserved_checks[0],'promoted':False}
    save(directory/'resumo.json',summary)
    for path,h in sources.items():assert digest(path)==h
    for path,h in code.items():assert digest(ROOT/path)==h
    for path,h in plan['inputs'].items():assert digest(ROOT/path)==h
    save(directory/'verificacao.json',{'four_oof_controls_exact':True,'external_baseline_exact':True,'source_hashes_unchanged':True,'serialized_oof_frames':1064,'external_frames':45*len(external),'preserved_base_checks':preserved_checks[0],'actual_fits':cache.actual_fits})
    state['status']='report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_round3_blobs_preservacao import report
    report(directory);state['status']='images_pending';save(directory/'execucao.json',state)
    from scripts.analise.imagens_round_hibrido import generate
    generate(directory);state['status']='completed';save(directory/'execucao.json',state)
    print('COMPLETE '+str(directory),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--executar',action='store_true');parser.add_argument('--somente-relatorio');args=parser.parse_args()
    if args.executar:run()
    elif args.somente_relatorio:
        from scripts.analise.relatorio_round3_blobs_preservacao import report
        report(args.somente_relatorio)
    else:parser.error('choose an action')
