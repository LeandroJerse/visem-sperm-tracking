"""Nested recovery-cut selection with fold-local reuse of identical SVM fits."""
import argparse
from copy import deepcopy
from unittest.mock import patch
import cv2
import joblib
import numpy as np
import sklearn,skimage
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.treinamento import evaluated_row,summarize
from scripts.hibridos import treino_blobs_recuperacao as training
from scripts.hibridos.selecao_blobs_recuperacao import nested,evaluate
from scripts.hibridos.cache_ajustes_cortes import CutFitCache
from scripts.hibridos.importar_revisao_blobs import validate_review,attach_review
from scripts.hibridos.executar_round0_blobs_recuperacao import BASE,CURRENT,verify_rows
from scripts.hibridos.executar_round1_blobs_negativos import INDEX as PREVIOUS
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,preflight,sample_data
from scripts.hibridos.versoes import archive_sources

INDEX=BASE/'round2_cortes_recuperacao.json'


def run():
    if INDEX.exists():raise FileExistsError('Round already registered; inspect before retrying')
    zero=ROOT/read(CURRENT)['batch'];one=ROOT/read(PREVIOUS)['batch']
    p0=read(zero/'plano.json');p1=read(one/'plano.json');s0=read(zero/'resumo.json');s1=read(one/'resumo.json')
    train,panel,sources=preflight();cv2.setNumThreads(1)
    for name,h in p1['code'].items():
        if name.startswith('algoritmos/') or name in ('scripts/hibridos/treino_blobs_recuperacao.py','scripts/hibridos/importar_revisao_blobs.py','scripts/hibridos/selecao_blobs_recuperacao.py'):
            if digest(ROOT/name)!=h:raise ValueError('implementation changed: '+name)
    review=validate_review(read(zero/'revisao_negativos/pendentes.json'),read(one/'revisao_importada.json'))
    items=[{**deepcopy(p0['conditions'][0]),'id':'r2c01','regime':'base'}]
    for mined in (0,1):
        for cut in (0.,1.5,3.,6.):
            c=deepcopy(p1['conditions'][mined]);c['id']=f'r2c{len(items)+1:02d}';c['regime']='mined' if mined else 'recovery';c['config']['recovery_threshold']=cut;items.append(c)
    name=stamp();directory=BASE/'round2'/name;directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))}
    inputs=[zero/'cache_r0c01.joblib',one/'cache_revisado.joblib',one/'revisao_importada.json',zero/'resumo.json',one/'resumo.json']
    plan={'round':'round2','cycle':'recuperacao_aninhada','conditions':items,'sources':sources,'code':code,'inputs':{str(p.relative_to(ROOT)):digest(p) for p in inputs},'design':'analise/plano_round2_blobs_cortes.md','design_sha256':digest(ROOT/'analise/plano_round2_blobs_cortes.md'),'budget':{'actual_fits':180,'logical_fit_upper_bound':585,'train_frames':133,'external_frames':45},'archives':archive_sources(code,'blobs','round2_cortes',name)}
    save(directory/'plano.json',plan);save(INDEX,{'batch':str(directory.relative_to(ROOT)),'previous':str(one.relative_to(ROOT))})
    state={'status':'checking_records','fits':0};save(directory/'execucao.json',state)
    base_records=joblib.load(inputs[0]);recovery_records=joblib.load(inputs[1])
    for i,sample in enumerate(train):
        image,anns=sample_data(sample)
        for records,cfg,reviewed in [(base_records,items[0]['config'],False),(recovery_records,items[1]['config'],True)]:
            fresh=training.prepare(image,anns,sample,cfg)
            if reviewed:attach_review(fresh,image,anns,review)
            for k in ('boxes','features','labels','annotations','origin','extra_negatives','reviewed_negative_mask'):
                np.testing.assert_array_equal(fresh[k],records[i][k])
            for k in ('group','video_id','frame','split','image_sha256','review'):assert fresh[k]==records[i][k],k
        if i%30==0:print(f'CHECK {i}/133',flush=True)
    records_by_id={c['id']:base_records if c['regime']=='base' else recovery_records for c in items}
    def progress(count,trace):
        assert count<=180;state.update(status='training',fits=count);save(directory/'execucao.json',state)
        print(f"FIT {count}/180 groups={trace['groups']} mined={trace['mined']}",flush=True)
    cache=CutFitCache(training.fit,progress)
    with patch.object(training,'fit',cache):outcome=nested(records_by_id,items,'r2c01',585)
    save(directory/'selecao_interna.json',outcome);save(directory/'predicoes_aninhadas.json',outcome['outer_predictions'])
    verify_rows(read(directory/'predicoes_aninhadas.json'),outcome['outer'])
    groups=sorted({r['group'] for r in base_records})
    for c,trial in zip(items,outcome['final_trials']):
        records=records_by_id[c['id']];rows=[]
        for held in groups:
            model,_=cache([r for r in records if r['group']!=held],c['options'],c['config'],c['threshold'],c['mining'])
            rows.extend(evaluate([r for r in records if r['group']==held],model,c['threshold']))
        assert summarize(rows)==trial['summary'];save(directory/f"predicoes_oof_{c['id']}.json",rows)
        verify_rows(read(directory/f"predicoes_oof_{c['id']}.json"),trial['summary'])
    trials={t['id']:t['summary'] for t in outcome['final_trials']}
    assert trials['r2c01']==s0['internal'][0]['summary']
    assert trials['r2c02']=={k:v for k,v in s1['internal'][0].items() if k!='id'}
    assert trials['r2c06']=={k:v for k,v in s1['internal'][1].items() if k!='id'}
    selected=outcome['final_decision']['selected'];external=[];model_inputs={}
    selected_ids=list(dict.fromkeys(['r2c01','r2c02','r2c06',selected]))
    for identifier in selected_ids:
        c=next(c for c in items if c['id']==identifier)
        origin=ROOT/s0['external'][0]['model'] if c['regime']=='base' else ROOT/'algoritmos/hibridos/modelos/blobs/round1'/one.name/('r1c02' if c['regime']=='mined' else 'r1c01')
        model=algorithm.load_model(origin);model=dict(model);model['config']=deepcopy(c['config'])
        model_inputs[str(origin.relative_to(ROOT))]=digest(origin/'model.joblib')
        destination=ROOT/'algoritmos/hibridos/modelos/blobs/round2'/name/identifier;destination.mkdir(parents=True)
        joblib.dump(model,destination/'model.joblib');save(destination/'model.json',{'sha256':digest(destination/'model.joblib'),'config':model['config'],'groups':model['groups'],'code':code,'source_model':str(origin.relative_to(ROOT)),'source_sha256':digest(origin/'model.joblib'),'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}})
        loaded=algorithm.load_model(destination);rows=[]
        for sample in panel:
            image,anns=sample_data(sample);pred=algorithm.predict(image,loaded)
            for a,b in zip(pred,algorithm.predict(image,model)):np.testing.assert_array_equal(a,b)
            rows.append(evaluated_row({**sample,'annotations':anns},pred[0],pred[1]))
        summary=summarize(rows);save(directory/f'predicoes_{identifier}.json',rows);verify_rows(read(directory/f'predicoes_{identifier}.json'),summary)
        reference={'r2c01':zero/'predicoes_r0c01.json','r2c02':one/'predicoes_r1c01.json','r2c06':one/'predicoes_r1c02.json'}
        if identifier in reference:assert rows==read(reference[identifier]),identifier
        external.append({'id':identifier,**summary})
    summary={'round':'round2','conditions':items,'decision':outcome['final_decision'],'internal':outcome['final_trials'],'nested':outcome['outer'],'fold_choices':[{'held_out':f['held_out'],'selected':f['decision']['selected']} for f in outcome['folds']],'external':external,'classics':s0['classics'],'fits':cache.actual_fits,'logical_fits':outcome['fits_executed'],'promoted':False}
    save(directory/'resumo.json',summary);save(directory/'modelos_origem.json',model_inputs)
    for path,h in sources.items():assert digest(path)==h,path
    for path,h in code.items():assert digest(ROOT/path)==h,path
    for path,h in plan['inputs'].items():assert digest(ROOT/path)==h,path
    save(directory/'verificacao.json',{'three_oof_controls_exact':True,'three_external_controls_exact':True,'source_hashes_unchanged':True,'decoded_records_recomputed':266,'serialized_oof_frames':1330,'serialized_external_frames':45*len(external),'loaded_equivalence_frames':45*len(external),'actual_fits':cache.actual_fits,'original_models_retrained':False})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_round2_blobs_cortes import report
    report(directory);state['status']='completed';save(directory/'execucao.json',state)
    from scripts.analise.imagens_round_hibrido import generate
    state['status']='images_pending';save(directory/'execucao.json',state)
    generate(directory);state['status']='completed';save(directory/'execucao.json',state)
    print('COMPLETE '+str(directory),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--executar',action='store_true');parser.add_argument('--somente-relatorio');args=parser.parse_args()
    if args.executar:run()
    elif args.somente_relatorio:
        from scripts.analise.relatorio_round2_blobs_cortes import report
        report(args.somente_relatorio)
    else:parser.error('choose an action')
