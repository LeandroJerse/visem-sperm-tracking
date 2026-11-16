"""Fixed paired LOGO comparison of human-reviewed hard-negative mining."""
import argparse
from copy import deepcopy
import cv2
import joblib
import numpy as np
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.treinamento import evaluated_row,summarize
from scripts.hibridos import treino_blobs_recuperacao as training
from scripts.hibridos.importar_revisao_blobs import validate_review,attach_review
from scripts.hibridos.selecao_blobs_recuperacao import evaluate
from scripts.hibridos.executar_round0_blobs_recuperacao import verify_rows,BASE,CURRENT
from scripts.hibridos.ciclo_blobs_escalas import ROOT,read,save,digest,stamp,preflight,sample_data,dominates,scores
from scripts.hibridos.versoes import archive_sources

INDEX=BASE/'round1_negativos_revisados.json'


def run():
    if INDEX.exists():raise FileExistsError('Round already registered; inspect before retrying')
    previous=ROOT/read(CURRENT)['batch'];old_plan=read(previous/'plano.json');old=read(previous/'resumo.json')
    train,panel,sources=preflight();cv2.setNumThreads(1)
    review_path=previous/'revisao_negativos/revisao_recebida_20261006.json'
    submitted=validate_review(read(previous/'revisao_negativos/pendentes.json'),read(review_path))
    items=[]
    for i in range(2):
        item=deepcopy(old_plan['conditions'][2]);item['id']=f'r1c{i+1:02d}';item['mining']['rounds']=i;items.append(item)
    # Validate only reused model/feature code against the prior execution.
    for name,h in old_plan['code'].items():
        if name.startswith('algoritmos/') or name=='scripts/hibridos/treino_blobs_recuperacao.py':
            if digest(ROOT/name)!=h:raise ValueError('reused implementation changed: '+name)
    name=stamp();directory=BASE/'round1'/name;directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))}
    plan={'round':'round1','cycle':'recuperacao_aninhada','previous':str(previous.relative_to(ROOT)),'conditions':items,'sources':sources,'code':code,'review_sha256':digest(review_path),'previous_summary_sha256':digest(previous/'resumo.json'),'design':'analise/plano_round1_blobs_negativos.md','design_sha256':digest(ROOT/'analise/plano_round1_blobs_negativos.md'),'budget':{'pipeline_fits':30,'train_frames':133,'external_frames':45},'archives':archive_sources(code,'blobs','round1_negativos',name)}
    save(directory/'plano.json',plan);save(directory/'revisao_importada.json',submitted);save(INDEX,{'batch':str(directory.relative_to(ROOT)),'previous':plan['previous']})
    state={'status':'extracting','fits':0};save(directory/'execucao.json',state)
    records=[]
    for i,sample in enumerate(train):
        image,annotations=sample_data(sample);record=training.prepare(image,annotations,sample,items[0]['config'])
        records.append(attach_review(record,image,annotations,submitted))
        if i%30==0:print(f'EXTRACT {i}/133',flush=True)
    assert sum(int(r['reviewed_negative_mask'].sum()) for r in records)==16
    joblib.dump(records,directory/'cache_revisado.joblib',compress=3)
    def fit(rows,item):
        model,trace=training.fit(rows,item['options'],item['config'],item['threshold'],item['mining'])
        state['fits']+=1+trace['rounds'];state['status']='training';save(directory/'execucao.json',state)
        print(f"FIT {state['fits']}/30 mined={trace['mined']}",flush=True)
        return model,trace
    groups=sorted({r['group'] for r in records});internal=[];external=[];folds=[];complete_mined=0
    for item in items:
        rows=[]
        for held in groups:
            fitting=[r for r in records if r['group']!=held];held_rows=[r for r in records if r['group']==held]
            model,trace=fit(fitting,item);assert held not in trace['groups']
            rows.extend(evaluate(held_rows,model,item['threshold']))
            if item['mining']['rounds']:folds.append({'held_out':held,'mining':trace})
        summary=summarize(rows);save(directory/f"predicoes_oof_{item['id']}.json",rows);verify_rows(read(directory/f"predicoes_oof_{item['id']}.json"),summary)
        internal.append({'id':item['id'],**summary})
        if item['id']=='r1c01':assert summary==old['internal'][2]['summary'],'OOF control mismatch'
        model,trace=fit(records,item)
        if item['mining']['rounds']:complete_mined=trace['mined']
        model_dir=ROOT/'algoritmos/hibridos/modelos/blobs/round1'/name/item['id'];model_dir.mkdir(parents=True)
        joblib.dump(model,model_dir/'model.joblib');save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),'config':model['config'],'groups':model['groups'],'counts':model['counts'],'mining':trace,'code':code,'inference_module':'algoritmos.hibridos.blobs_recuperacao'})
        loaded=algorithm.load_model(model_dir);rows=[]
        for sample in panel:
            image,annotations=sample_data(sample);prediction=algorithm.predict(image,loaded)
            for a,b in zip(prediction,algorithm.predict(image,model)):np.testing.assert_array_equal(a,b)
            rows.append(evaluated_row({**sample,'annotations':annotations},prediction[0],prediction[1]))
        summary=summarize(rows);save(directory/f"predicoes_{item['id']}.json",rows);verify_rows(read(directory/f"predicoes_{item['id']}.json"),summary)
        external.append({'id':item['id'],**summary})
        if item['id']=='r1c01':assert rows==read(previous/'predicoes_r0c03.json'),'external control mismatch'
    save(directory/'folds.json',folds)
    internal.append({'id':'r0c01_ref',**old['internal'][0]['summary']});external.append({**old['external'][0],'id':'r0c01_ref'})
    summary={'round':'round1','internal':internal,'external':external,'classics':old['classics'],'folds':folds,'fits':state['fits'],'complete_mined':complete_mined,'criterion_passed':dominates(scores(internal[1]),scores(internal[0])),'promoted':False}
    save(directory/'resumo.json',summary)
    for path,h in sources.items():assert digest(path)==h,path
    for path,h in code.items():assert digest(ROOT/path)==h,path
    assert digest(review_path)==plan['review_sha256']
    save(directory/'verificacao.json',{'control_oof_exact':True,'control_external_exact':True,'source_hashes_unchanged':True,'reviewed_negatives':16,'possible_excluded':['n011','n012'],'serialized_oof_frames':266,'serialized_external_frames':90,'loaded_equivalence_frames':90,'train_only_mining':True})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_round1_blobs_negativos import report
    report(directory);state['status']='completed';save(directory/'execucao.json',state)
    from scripts.analise.imagens_round_hibrido import generate
    state['status']='images_pending';save(directory/'execucao.json',state)
    generate(directory);state['status']='completed';save(directory/'execucao.json',state)
    print('COMPLETE '+str(directory),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--executar',action='store_true');parser.add_argument('--somente-relatorio');args=parser.parse_args()
    if args.executar:run()
    elif args.somente_relatorio:
        from scripts.analise.relatorio_round1_blobs_negativos import report
        report(args.somente_relatorio)
    else:parser.error('choose an action')
