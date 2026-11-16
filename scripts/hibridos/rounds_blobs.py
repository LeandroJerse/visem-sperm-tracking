"""Execute the authorized, bounded blobs round1 and verify every contrast."""
import argparse
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile, ZIP_DEFLATED
import cv2
import joblib
import numpy as np
import sklearn
import skimage
from algoritmos.hibridos import blobs as algorithm
from algoritmos.hibridos.treinamento import training_record, select_model, evaluated_row, summarize
from scripts.hibridos.executar_rodada import ROOT, MANIFEST, digest, save
from scripts.hibridos.rounds_limiarizacao import read, evidence_rows, coverage
from scripts.hibridos.plano_limiarizacao import choose
from scripts.hibridos.plano_blobs import candidates
from scripts.limiarizacao.hibrido import read_manifest, load_sample
from scripts.analise.relatorio_rounds_blobs import generate


def prepare():
    _, samples = read_manifest(MANIFEST)
    train = [s for s in samples if s['split'] == 'train']
    panel = [s for s in samples if s['split'] == 'validation']
    if len(train) != 133 or len(panel) != 45 or len(samples) != 178:
        raise ValueError('Unexpected partition; no final samples permitted')
    if {s['video_id'] for s in train} & {s['video_id'] for s in panel}:
        raise ValueError('Participant leakage')
    batches = sorted((ROOT/'resultados/frame-to-frame/blobs_hibrido/round0').glob('batch__*/execucao.json'))
    baseline = [p.parent for p in batches if read(p)['status'] == 'completed'][-1]
    initial = read(baseline/'plano.json')
    audit = next(r for r in read(ROOT/'analise/verificacao_round0_hibridos.json') if r['family'] == 'blobs')
    for name in ('plano.json', 'resumo.json', 'predicoes_SVM.json'):
        if digest(baseline/name) != audit['files'][name]:raise ValueError('Baseline changed: '+name)
    for name, expected in initial['sources'].items():
        if digest(name) != expected:raise ValueError('Original changed: '+name)
    model = algorithm.load_model(ROOT/read(baseline/'execucao.json')['model'])
    previous = {'config':model['config'],'options':model['options'],'threshold':model['threshold']}
    items = candidates(previous)
    # Complete active-source archive; historical bundles are not executable dependencies.
    paths = [p for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py')
             if not any(part in ('historico','__pycache__') for part in p.relative_to(ROOT).parts)]
    code = {p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    plan = {'family':'blobs','round':'round1',
            'hypothesis':'A margem de seis pixels do round0 pode limitar a correspondência IoU; testar apenas a geometria das caixas, sem alterar o gerador ou hiperparâmetros SVM.',
            'previous_batch':str(baseline.relative_to(ROOT)), 'previous_summary_sha256':digest(baseline/'resumo.json'),
            'candidates':items,'sources':initial['sources'],'code':code,'manifest':read(MANIFEST),
            'selection':'Maximum pooled individual OOF F1, training participants only; retain first control on exact ties',
            'budget':{'conditions':len(items),'oof_evaluations':len(items)*133,'external_selected_only':45,'fold_fits':len(items)*2,'refits':len(items)},
            'seed':42,'exposure':'Historically observed data; adaptive OOF reuse; no unseen-test claim',
            'stop':'Complete round1 only; no selection/final videos or expansion based on external results',
            'architecture_migration':'analise/reorganizacao_codigo_20261005.json',
            'migration_sha256':digest(ROOT/'analise/reorganizacao_codigo_20261005.json')}
    return plan, train, panel, baseline


def execute():
    plan, train, panel, baseline = prepare()
    stamp = 'batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory = ROOT/'resultados/frame-to-frame/blobs_hibrido/round1'/stamp
    model_dir = ROOT/'algoritmos/hibridos/modelos/blobs/round1'/stamp
    directory.mkdir(parents=True,exist_ok=False);model_dir.mkdir(parents=True,exist_ok=False)
    archives = {}
    for category, prefix in [('algoritmos','algoritmos/hibridos/historico'),('scripts','scripts/historico')]:
        target = ROOT/prefix/'blobs/round1'/stamp/'codigo.zip';target.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(target,'x',ZIP_DEFLATED) as archive:
            for name in plan['code']:
                if name.startswith(category+'/'):archive.writestr(name,(ROOT/name).read_bytes())
        with ZipFile(target) as archive:
            for name in archive.namelist():
                if hashlib.sha256(archive.read(name)).hexdigest()!=plan['code'][name]:raise ValueError('Source archive differs')
        archives[category]={'path':str(target.relative_to(ROOT)),'sha256':digest(target)}
    plan['code_archives']=archives;save(directory/'plano.json',plan)
    plan_dir=ROOT/'scripts/hibridos/blobs/rodadas/round1';plan_dir.mkdir(parents=True,exist_ok=True);save(plan_dir/f'{stamp}.json',plan)
    state={'status':'running','family':'blobs','round':'round1','model':str(model_dir.relative_to(ROOT))};save(directory/'execucao.json',state)
    previous = read(baseline/'resumo.json');trials=[];winner_model=None;winner_rows=None;best_score=-1
    for item in plan['candidates']:
        records=[]
        for sample in train:
            image,annotations,_=load_sample(sample)
            ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in annotations],float).reshape(-1,5)
            records.append(training_record(image,algorithm.generate_candidates(image,item['config']),ann,sample))
        model,best,_,rows=select_model(records,algorithm,item['config'],[item['options']],[item['threshold']])
        trial={**item,'selection_split':'train_oof','oof':{'aggregate':best['aggregate'],'by_video':best['by_video']},
               'folds':best['folds'],'coverage':coverage(records),'training_counts':model['counts']}
        save(directory/f"predicoes_oof_{item['id']}.json",rows)
        assert summarize(evidence_rows(read(directory/f"predicoes_oof_{item['id']}.json")))==trial['oof']
        score=trial['oof']['aggregate']['por_grupo']['individuos']['f1'];trials.append(trial)
        if score>best_score:best_score=score;winner_model=model;winner_rows=rows
        save(directory/'selecao_interna.json',trials);print(f"blobs round1 {item['id']} margin={item['config']['classic']['caixa']['pixels']} OOF F1={score:.6f}",flush=True)
    if abs(trials[0]['oof']['aggregate']['por_grupo']['individuos']['f1']-previous['training']['oof_f1'])>1e-12:
        raise ValueError('Round0 control failed to reproduce')
    selected=choose(trials);save(directory/'predicoes_oof.json',winner_rows)
    joblib.dump(winner_model,model_dir/'model.joblib')
    save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),'config':winner_model['config'],'options':winner_model['options'],
         'threshold':winner_model['threshold'],'groups':winner_model['groups'],'code':plan['code'],
         'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__},
         'results':str(directory.relative_to(ROOT)),'negative_policy':winner_model['negative_policy']})
    loaded=algorithm.load_model(model_dir);rows=[];seconds=0.
    for sample in panel:
        image,annotations,_=load_sample(sample);ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in annotations],float).reshape(-1,5)
        start=perf_counter();boxes,labels,_=algorithm.predict(image,winner_model);seconds+=perf_counter()-start
        b,l,_=algorithm.predict(image,loaded);np.testing.assert_array_equal(boxes,b);np.testing.assert_array_equal(labels,l)
        rows.append(evaluated_row({**sample,'annotations':ann},boxes,labels))
    save(directory/'predicoes_SVM.json',rows);external=summarize(evidence_rows(read(directory/'predicoes_SVM.json')));external['id']='round1'
    assert external['aggregate']==summarize(rows)['aggregate']
    prior=next(r for r in previous['results'] if r['kind']=='hybrid');prior={**prior,'id':'round0'}
    before=prior['aggregate']['por_grupo']['individuos'];after=external['aggregate']['por_grupo']['individuos']
    interpretation=f"F1 externo: {before['f1']:.6f} para {after['f1']:.6f}; TP {before['tp']} para {after['tp']}, FP {before['fp']} para {after['fp']}, FN {before['fn']} para {after['fn']}. Escolha feita antes de consultar esse painel."
    data={'family':'blobs','round':'round1','selected':selected,'candidates':trials,'external':external,'previous_external':prior,
          'comparisons':[r for r in previous['results'] if r['kind']=='classic']+[prior,external],
          'model':str(model_dir.relative_to(ROOT)),'seconds':seconds,'training_counts':winner_model['counts'],'interpretation':interpretation}
    save(directory/'resumo.json',data)
    for name,expected in plan['sources'].items():
        if digest(name)!=expected:raise ValueError('Original changed: '+name)
    for name,expected in plan['code'].items():
        if digest(ROOT/name)!=expected:raise ValueError('Code changed during execution: '+name)
    save(directory/'verificacao.json',{'oof_evaluations':133*len(trials),'external_evaluations':45,'previous_oof_reproduced':True,
         'model_reload_predictions_reproduced':45,'serialized_metrics_verified':True,'originals_unchanged':len(plan['sources'])})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    generate(directory);state['status']='completed';save(directory/'execucao.json',state)
    print(f'BLOBS ROUND1 COMPLETE {directory}\n{interpretation}',flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--conferir',action='store_true');parser.add_argument('--somente-relatorio',type=Path)
    args=parser.parse_args();cv2.setNumThreads(1)
    if args.somente_relatorio:print(generate(args.somente_relatorio))
    elif args.conferir:
        plan,_,_,_=prepare();print(json.dumps({'budget':plan['budget'],'baseline':plan['previous_batch'],'margins':[r['config']['classic']['caixa']['pixels'] for r in plan['candidates']]}))
    else:execute()
