"""Finish temporal image rounds from saved screening outputs, with grouped fits."""
from pathlib import Path
from time import perf_counter
import cv2,importlib
from scripts.temporais.planos import ROOT,read,save,build_round_plan,entry_rank
from scripts.temporais.ciclo import INDEX
from scripts.temporais.executar import preflight,finish,stamp
from scripts.temporais.treinamento import build_records,fit_development,validate_nested,fast_counts
from scripts.temporais.frames import file_digest
from scripts.temporais.proveniencia import snapshot


def stored_predictions(index,key,conditions):
    result={}
    for cfg in conditions:
        paths=[Path(index['rounds'][f'{key}/round{n}'])/f'predicoes_{cfg["id"]}.json' for n in range(3,-1,-1)]
        path=next((p for p in paths if p.exists()),None)
        if path is None:raise ValueError('missing screened condition')
        result[cfg['id']]=read(path)
    return result


def classic_nested(predictions,conditions):
    groups=sorted({r['participant'] for r in predictions['k1']});rows=[];folds=[]
    for held in groups:
        trials=[]
        for cid,values in predictions.items():
            counts=sum((fast_counts(r['annotations'],r['boxes'],r['labels']) for r in values if r['participant']!=held))
            tp,fp,fn=map(int,counts);score=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else -1
            trials.append(dict(id=cid,f1=score))
        best=min(trials,key=lambda t:entry_rank(t,conditions))
        rows.extend(r for r in predictions[best['id']] if r['participant']==held)
        folds.append(dict(held=held,chosen=best,training_participants=[g for g in groups if g!=held],choices=trials))
    return rows,folds


def run_training():
    cv2.setNumThreads(2)
    index=read(INDEX);refs=read(ROOT/'analise/referencias_temporais_20261018.json')
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    samples=[s for s in inventory['samples'] if s['split']=='train'];fits={4:0,5:0}
    for number in (4,5):
        for family in ('limiarizacao','blobs','watershed'):
            for variant in ('classico','hibrido'):
                key=f'{family}_{variant}';step=f'{key}/round{number}'
                if step in index['rounds']:
                    audit=Path(index['rounds'][step])/'treinamento.json'
                    if audit.exists():fits[number]+=read(audit).get('fits',0)
                    continue
                # Both stages use the identical shortlist fixed before training.
                prior=read(Path(index['rounds'][f'{key}/round3'])/'resumo.json')
                plan=build_round_plan(number,family,variant,refs[key]['reference'],prior)
                plan.update(samples=samples,evaluation_scope=('OOF_with_apparent_hyperparameter_selection' if number==4 else 'nested_LOGO_on_exploratory_shortlist'))
                if variant=='hibrido':
                    native=importlib.import_module('scripts.temporais.'+family).load_reference(plan['reference'])['_model']
                    plan['options']={**native['options'],'classify':'classification' in native,'nms':native.get('nms',.5)}
                    plan['model_directory']=str(ROOT/f'algoritmos/hibridos/modelos/{family}/temporal/cycle_20261018')
                    plan['budget']=(300 if number==4 else 2000)-fits[number]
                else:plan['evaluation_scope']='cached_screening_continuity_no_training' if number==4 else 'grouped_selection_on_exploratory_shortlist'
                plan['sources']={str(Path(index['rounds'][f'{key}/round3'])/'resumo.json'):file_digest(Path(index['rounds'][f'{key}/round3'])/'resumo.json')}
                preflight(plan)
                plan['provenance']=snapshot()
                branch=family+('_hibrido' if variant=='hibrido' else '')+'_temporal'
                batch=ROOT/'resultados/frame-to-frame'/branch/f'round{number}'/stamp();batch.mkdir(parents=True)
                save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
                save(ROOT/f'scripts/temporais/planos/{key}/round{number}.json',plan)
                try:
                    if variant=='hibrido':
                        started=perf_counter()
                        records=build_records(plan['reference'],plan['conditions'],samples,Path(plan['model_directory'])/'features')
                        outcome=fit_development(records,plan) if number==4 else validate_nested(records,plan)
                        outcome['wall_seconds_features_and_fits']=perf_counter()-started
                        fits[number]+=outcome['fits'];save(batch/'treinamento.json',outcome)
                        if number==4:predictions={cid:r['rows'] for cid,r in outcome['results'].items()}
                        else:predictions={'k1':outcome['control_rows'],'nested_selection':outcome['rows']}
                    else:
                        predictions=stored_predictions(index,key,plan['conditions'])
                        if number==5:
                            selected,folds=classic_nested(predictions,plan['conditions']);save(batch/'selecao_interna.json',folds)
                            predictions={'k1':predictions['k1'],'nested_selection':selected}
                    if number==5:
                        plan['screened_conditions']=plan['conditions']
                        base=next(c for c in plan['conditions'] if c['id']=='k1')
                        plan['conditions']=[base,dict(base,id='nested_selection',selection_mode='per_outer_fold')]
                        save(batch/'plano.json',plan)
                    finish(batch,plan,predictions,{})
                except Exception as error:
                    save(batch/'execucao.json',dict(status='failed',error=repr(error)));raise
                index['rounds'][step]=str(batch);save(INDEX,index);print('DONE',step,batch,flush=True)
    index.update(status='image_rounds_0_5_computed',training_fits=fits);save(INDEX,index)


if __name__=='__main__':run_training()
