"""Audit persisted temporal fits without retraining or modifying models."""
from pathlib import Path
import joblib,numpy as np
from sklearn.preprocessing import StandardScaler
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest
from scripts.temporais.ciclo import INDEX


def inspect_model(model,expected_groups):
    if sorted(model['groups'])!=sorted(expected_groups):raise ValueError('model training groups differ')
    count=sum(model['counts'][key] for key in ('positive0','positive2','negative'))
    acceptance=model['acceptance'];scaler=acceptance.steps[0][1]
    if not isinstance(scaler,StandardScaler) or np.any(np.asarray(scaler.n_samples_seen_)!=count):raise ValueError('scaler training sample count differs')
    if scaler.n_features_in_!=model['dimensions']:raise ValueError('feature dimensions differ')
    heads={}
    for name in ('acceptance','classification'):
        head=model.get(name)
        if head is None:continue
        classifier=head.steps[-1][1] if hasattr(head,'steps') else head
        iterations=getattr(classifier,'n_iter_',None);limit=getattr(classifier,'max_iter',None)
        maximum=int(np.max(iterations)) if iterations is not None else None
        if maximum is not None and limit is not None and limit>0 and maximum>=limit:raise ValueError('classifier reached iteration limit')
        heads[name]=dict(iterations=maximum,limit=limit,estimator=type(classifier).__name__)
    return dict(training_samples=count,groups=list(model['groups']),heads=heads)


def audit_training(batch):
    batch=Path(batch);plan=read(batch/'plano.json');training=read(batch/'treinamento.json')
    directory=Path(plan['model_directory']);allowed={s['participant'] for s in plan['samples']};identities={}
    for fold in training['audit']:
        if set(fold['train'])&set(fold['held']) or not set(fold['train']+fold['held'])<=allowed:raise ValueError('invalid fold partition')
        previous=identities.setdefault(fold['model_key'],fold['train'])
        if previous!=fold['train']:raise ValueError('model reused for different training groups')
    for result in training.get('results',{}).values():
        path=Path(result['model_path']);meta=read(path.with_suffix('.json'))
        if file_digest(path)!=result['model_sha256'] or meta['sha256']!=result['model_sha256']:raise ValueError('final model hash differs')
        model=joblib.load(path)
        if model['threshold']!=result['selection']['threshold']:raise ValueError('selected cutoff differs')
        inspect_model(model,allowed);identities[meta['training_model_key']]=sorted(allowed)
    models={}
    for key,groups in identities.items():
        path=directory/(key+'.joblib');meta=read(path.with_suffix('.json'))
        if file_digest(path)!=meta['sha256']:raise ValueError('fold model hash differs')
        model=joblib.load(path)
        if list(meta['identity']['groups'])!=list(groups):raise ValueError('fold metadata differs')
        if model['options']!=meta['identity']['options']:raise ValueError('fitted options differ')
        if any(file_digest(ROOT/p)!=sha for p,sha in model['runtime_hashes'].items()):raise ValueError('model runtime changed')
        record_key=meta['identity']['records'];record_path=directory/'features'/(record_key+'.joblib')
        record_meta=read(record_path.with_suffix('.json'))
        if file_digest(record_path)!=record_meta['sha256']:raise ValueError('training features changed')
        models[key]=inspect_model(model,groups)
    result=dict(status='checked',fold_calls=len(training['audit']),distinct_models=len(models),models=models,
                new_fits=training['fits'],head_fits=training['head_fits'],cache_hits=training['cache_hits'],
                training_json_sha256=file_digest(batch/'treinamento.json'),auditor_sha256=file_digest(__file__))
    save(batch/'auditoria_treino.json',result)
    print('TRAIN AUDIT',plan['family'],plan['round'],len(models),'models checked',flush=True)
    return result


def run():
    for key,batch in read(INDEX)['rounds'].items():
        if 'hibrido' in key and key.endswith(('/round4','/round5')):audit_training(batch)


if __name__=='__main__':run()
