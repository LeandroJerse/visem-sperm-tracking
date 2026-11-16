"""Run authorized threshold hybrid rounds with train-only selection."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import cv2
import sklearn
import skimage
from algoritmos.hibridos import limiarizacao as algorithm
from algoritmos.hibridos.proposals import overlap
from algoritmos.hibridos.treinamento import training_record, select_model, evaluated_row, summarize
from scripts.limiarizacao.hibrido import read_manifest, load_sample
from scripts.hibridos.executar_rodada import ROOT, MANIFEST, digest, save
from scripts.hibridos.plano_limiarizacao import candidates, choose, PURPOSES
from scripts.analise.relatorio_rounds_limiarizacao import generate

RESULTS=ROOT/'resultados/frame-to-frame/limiarizacao_hibrido'
MODELS=ROOT/'algoritmos/hibridos/modelos/limiarizacao'


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def latest(number):
    paths=sorted((RESULTS/f'round{number}').glob('batch__*/execucao.json'))
    completed=[p.parent for p in paths if read(p)['status']=='completed']
    if not completed:raise ValueError(f'round{number} has no completed batch')
    return completed[-1]


def evidence_rows(rows):
    return [evaluated_row({**r,'annotations':np.array(r['annotations']).reshape(-1,5)},np.array(r['boxes']).reshape(-1,4),r['labels']) for r in rows]


def coverage(records):
    counts={str(k):{'covered':0,'annotations':0} for k in (0,1,2)}
    for record in records:
        anns=record['annotations'];boxes=record['boxes']
        hits=(overlap(boxes,anns[:,1:])>=.5).any(axis=0) if len(boxes) else np.zeros(len(anns),bool)
        for k in (0,1,2):
            keep=anns[:,0]==k;counts[str(k)]['annotations']+=int(keep.sum());counts[str(k)]['covered']+=int((hits&keep).sum())
    return counts


def context():
    _,samples=read_manifest(MANIFEST)
    if any(s['split']=='test' for s in samples):raise ValueError('final test is outside this sequence')
    train=[s for s in samples if s['split']=='train'];panel=[s for s in samples if s['split']=='validation']
    if len(train)!=133 or len(panel)!=45:raise ValueError('unexpected sample panel')
    initial=latest(0);initial_plan=read(initial/'plano.json')
    for p,h in initial_plan['sources'].items():
        if digest(p)!=h:raise ValueError('source changed since round0: '+p)
    # Keep previously verified controls tied to their recorded file hashes.
    audit=read(ROOT/'analise/verificacao_round0_hibridos.json')
    entry=next(r for r in audit if r['family']=='limiarizacao')
    for name in ('resumo.json','predicoes_SVM.json','plano.json'):
        if digest(initial/name)!=entry['files'][name]:raise ValueError('round0 control changed: '+name)
    from algoritmos.hibridos.proveniencia import current_source_map
    code=current_source_map(initial_plan['code'])
    for p in [Path(__file__),ROOT/'scripts/hibridos/plano_limiarizacao.py',ROOT/'scripts/analise/relatorio_rounds_limiarizacao.py']:
        code[p.relative_to(ROOT).as_posix()]=digest(p)
    for p,h in code.items():
        if digest(ROOT/p)!=h:raise ValueError('baseline source changed: '+p)
    return train,panel,initial,initial_plan,code


def run(number,cache):
    train,panel,initial,initial_plan,code=context()
    previous_dir=latest(number-1);previous_summary=read(previous_dir/'resumo.json')
    previous_state=read(previous_dir/'execucao.json');previous_model=algorithm.load_model(ROOT/previous_state['model'])
    previous={'config':previous_model['config'],'options':previous_model['options'],'threshold':previous_model['threshold']}
    previous_external=next(r for r in previous_summary['results'] if r['kind']=='hybrid') if number==1 else previous_summary['external']
    items=candidates(number,previous)
    stamp='batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory=RESULTS/f'round{number}'/stamp;model_dir=MODELS/f'round{number}'/stamp
    directory.mkdir(parents=True,exist_ok=False);model_dir.mkdir(parents=True,exist_ok=False)
    plan={'family':'limiarizacao','round':f'round{number}','hypothesis':PURPOSES[number],
        'previous_batch':str(previous_dir.relative_to(ROOT)),'previous_summary_sha256':digest(previous_dir/'resumo.json'),
        'candidates':items,'selection_split':'train_oof','criterion':'pooled individual F1; previous control first on exact ties',
        'samples':read(MANIFEST),'sources':initial_plan['sources'],'code':code,'seed':42,
        'budget':{'configurations':len(items),'fold_fits':2*len(items),'refits':len(items),'training_frames':133,'external_frames_selected_only':45},
        'stop':'Complete listed contrasts only; no expansion from external-panel scores',
        'negative_policy':'same homogeneous annotation-distant policy as round0',
        'exposure':'Previously observed data; adaptive reuse of fixed OOF groups; no unseen-test claim'}
    save(directory/'plano.json',plan)
    plans=ROOT/'scripts/hibridos/limiarizacao/rodadas'/f'round{number}';plans.mkdir(parents=True,exist_ok=True);save(plans/f'{stamp}.json',plan)
    state={'status':'running','round':plan['round'],'model':str(model_dir.relative_to(ROOT))};save(directory/'execucao.json',state)
    trials=[];winner_model=None;winner_rows=None;best_score=-1
    for item in items:
        key=json.dumps(item['config'],sort_keys=True)
        if key not in cache:
            records=[]
            for index,sample in enumerate(train):
                image,annotations,_=load_sample(sample)
                ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in annotations],float).reshape(-1,5)
                records.append(training_record(image,algorithm.generate_candidates(image,item['config']),ann,sample))
                if index%60==0:print(f"round{number} {item['id']}: extraction {index}/133",flush=True)
            cache[key]=records
        records=cache[key]
        model,best,_,rows=select_model(records,algorithm,item['config'],[item['options']],[item['threshold']])
        oof={'aggregate':best['aggregate'],'by_video':best['by_video']}
        row={**item,'selection_split':'train_oof','oof':oof,'folds':best['folds'],'coverage':coverage(records),'training_counts':model['counts']}
        trials.append(row);save(directory/f"predicoes_oof_{item['id']}.json",rows)
        score=oof['aggregate']['por_grupo']['individuos']['f1']
        print(f"round{number} {item['id']}: OOF F1={score:.6f}",flush=True)
        if score>best_score:best_score=score;winner_model=model;winner_rows=rows
        save(directory/'selecao_interna.json',trials)
    selected=choose(trials)
    # The first item must reproduce the previous stage's OOF evidence.
    if number==1:prior_oof=previous_summary['training']['oof_f1']
    else:prior_oof=previous_summary['selected']['oof']['aggregate']['por_grupo']['individuos']['f1']
    if abs(trials[0]['oof']['aggregate']['por_grupo']['individuos']['f1']-prior_oof)>1e-12:raise ValueError('previous OOF control did not reproduce')
    save(directory/'predicoes_oof.json',winner_rows)
    joblib.dump(winner_model,model_dir/'model.joblib')
    save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),'config':winner_model['config'],'groups':winner_model['groups'],
        'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__},
        'code':code,'options':winner_model['options'],'threshold':winner_model['threshold'],'results':str(directory.relative_to(ROOT))})
    loaded=algorithm.load_model(model_dir)
    rows=[];seconds=0.;reproduced=0
    for sample in panel:
        image,annotations,_=load_sample(sample)
        ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in annotations],float).reshape(-1,5)
        start=perf_counter();boxes,labels,_=algorithm.predict(image,winner_model);seconds+=perf_counter()-start
        check_boxes,check_labels,_=algorithm.predict(image,loaded)
        np.testing.assert_array_equal(boxes,check_boxes);np.testing.assert_array_equal(labels,check_labels);reproduced+=1
        rows.append(evaluated_row({**sample,'annotations':ann},boxes,labels))
    save(directory/'predicoes_SVM.json',rows)
    external=summarize(rows);external['id']=f'round{number}'
    assert external['aggregate']==summarize(evidence_rows(read(directory/'predicoes_SVM.json')))['aggregate']
    if number==5:
        old_rows=read(previous_dir/'predicoes_SVM.json')
        if rows!=old_rows:raise ValueError('frozen predictions differ from round4')
    initial_summary=read(initial/'resumo.json')
    comparisons=[r for r in initial_summary['results'] if r['kind']=='classic']
    base={**next(r for r in initial_summary['results'] if r['kind']=='hybrid'),'id':'round0'}
    comparisons += [base,external]
    current=external['aggregate']['por_grupo']['individuos'];prior=previous_external['aggregate']['por_grupo']['individuos']
    interpretation=f"F1 OOF {prior_oof:.4f} -> {best_score:.4f}; painel externo {prior['f1']:.4f} -> {current['f1']:.4f}; TP {prior['tp']} -> {current['tp']}; FP {prior['fp']} -> {current['fp']}. Seleção determinada exclusivamente pelo primeiro contraste (OOF)."
    summary={'selected':selected,'candidates':trials,'external':external,'previous_external':previous_external,'comparisons':comparisons,
        'seconds':seconds,'training_counts':winner_model['counts'],'model':str(model_dir.relative_to(ROOT)),'interpretation':interpretation}
    save(directory/'resumo.json',summary)
    for path,expected in plan['sources'].items():
        if digest(path)!=expected:raise ValueError('original changed: '+path)
    for path,expected in code.items():
        if digest(ROOT/path)!=expected:raise ValueError('code changed: '+path)
    save(directory/'verificacao.json',{'original_files_verified':len(plan['sources']),'reproduced_external_frames':reproduced,'previous_oof_reproduced':True,'serialized_counts_verified':True,'frozen_predictions_equal':True if number==5 else None})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    generate(directory)
    state['status']='completed';save(directory/'execucao.json',state)
    print(f"round{number} COMPLETE: {interpretation}\n{directory}",flush=True)
    return directory


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--round',type=int,choices=range(1,6))
    parser.add_argument('--todos',action='store_true')
    parser.add_argument('--conferir',action='store_true')
    parser.add_argument('--somente-relatorio',type=Path)
    args=parser.parse_args()
    if args.somente_relatorio:
        path=generate(args.somente_relatorio)
        state=read(args.somente_relatorio/'execucao.json')
        if state['status']=='metrics_verified_report_pending':state['status']='completed';save(args.somente_relatorio/'execucao.json',state)
        print(path);return
    if args.conferir:
        train,panel,initial,_,_=context();print(json.dumps({'train':len(train),'panel':len(panel),'round0':str(initial),'sequence':PURPOSES}));return
    if not args.todos and args.round is None:parser.error('choose --round or --todos')
    cache={}
    for number in range(1,6) if args.todos else [args.round]:run(number,cache)


if __name__=='__main__':main()
