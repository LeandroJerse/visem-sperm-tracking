"""Small-cycle LOGO fitting and nested evaluation with shared verified primitives."""
import hashlib,json,sys
from pathlib import Path
from importlib.metadata import version
import joblib,numpy as np
from algoritmos.hibridos.treino_pequenos import fit_filter
from algoritmos.hibridos.individuos_temporal import predict_record
from scripts.temporais.treinamento import TrainingContext as BaseContext,choose_cut,prediction_rows
from scripts.temporais.planos import ROOT,save,read
from scripts.temporais.frames import file_digest
from scripts.pequenos.registros import identity,source_hashes,environment
from scripts.pequenos.diagnostico import stage_coverage,case_audit


def save_selected_model(target,model,selection,key):
    target=Path(target);meta=target.with_suffix('.json')
    expected=dict(selection=selection,groups=model['groups'],training_model_key=key)
    if target.exists():
        previous=read(meta)
        if previous.get('sha256')!=file_digest(target) or any(previous.get(k)!=v for k,v in expected.items()):
            raise ValueError('selected model artifact or identity changed')
        return
    if meta.exists():raise ValueError('orphaned selected model metadata')
    joblib.dump(model,target);save(meta,dict(sha256=file_digest(target),**expected))


def decorate(rows,scored,cut,ctx):
    by_id={s['record']['id']:s for s in scored}
    for row in rows:
        s=by_id[row['id']];record=s['record'];model=s['model']
        scores=model['acceptance'].decision_function(record['features'][:,:model['dimensions']]) if len(record['boxes']) else np.empty(0)
        accepted=record['boxes'][scores>=cut]
        assigned=model['classification'].predict(record['features'][scores>=cut,:model['dimensions']]) if len(accepted) and model['classification'] is not None else np.zeros(len(accepted),int)
        stages=dict(proposals=record['boxes'].tolist(),accepted=accepted.tolist(),classified_individuals=accepted[np.isin(assigned,[0,2])].tolist(),individual_output=[b for b,c in zip(row['boxes'],row['labels']) if c in (0,2)])
        row.update(stages=stages,stage_coverage=stage_coverage(row['annotations'],stages),
                   case_audit=case_audit(row['annotations'],stages,row['boxes'],row['labels'],row['label_semantics']))
    return rows


class TrainingContext(BaseContext):
    def __init__(self,records,plan):
        super().__init__(records,plan['reference'],plan['options'],plan['model_directory'],plan['fit_budget'])
        self.conditions={c['id']:c for c in plan['conditions']};self.sources=source_hashes()
    def fit(self,cid,c,groups):
        groups=tuple(sorted(groups));rows=[r for r in self.records[cid] if r['group'] in groups]
        if set(groups)!={r['group'] for r in rows}:raise ValueError('training group mismatch')
        condition=self.conditions[cid];options={**self.options,'C':c,'small_weight':condition['small_weight']}
        payload=dict(options=options,groups=list(groups),records=rows[0]['fingerprint'],code=self.sources,environment=environment(),family=self.reference['family'],condition=condition)
        key=identity(payload)
        if key not in self.models:
            path=self.directory/(key+'.joblib')
            if path.exists():
                meta=read(path.with_suffix('.json'))
                if file_digest(path)!=meta['sha256'] or meta['identity']!=payload:raise ValueError('model cache mismatch')
                model=joblib.load(path);self.cache_hits+=1
                if any(version(name)!=v for name,v in model['runtime_versions'].items()):raise ValueError('model environment changed')
            else:
                if self.fits>=self.budget:raise ValueError('fit budget exceeded')
                model=fit_filter(rows,options,self.reference['family']);self.fits+=1;self.head_fits+=1+int(model['classification'] is not None)
                config={**self.reference['config'],'pequenos':dict(profile=condition['profile'],box_scale=condition['box_scale'],loader=self.reference['loader'])}
                model.update(config=config,source_loader=self.reference['loader'],condition=condition,runtime_hashes={k:v for k,v in self.sources.items() if k.startswith('algoritmos/')},runtime_versions={p:version(p) for p in ('numpy','scipy','scikit-learn','opencv-python','scikit-image')})
                joblib.dump(model,path);save(path.with_suffix('.json'),dict(sha256=file_digest(path),identity=payload,counts=model['counts'],weight_audit=model['weight_audit']))
                print('SMALL FIT',self.reference['family'],self.fits,cid,c,len(groups),flush=True)
            self.models[key]=model
        return self.models[key],key
    def score(self,cid,c,groups,held):
        rows=super().score(cid,c,groups,held);model,_=self.fit(cid,c,groups)
        for row in rows:row['model']=model
        return rows


def run_training(records,plan,nested=False):
    ctx=TrainingContext(records,plan);results={};search=[];folds=[]
    def select(cid,groups):
        choices=[]
        for c in (.1,1.,10.):
            best,cuts=choose_cut(ctx.logo(cid,c,groups));choices.append(dict(cid=cid,C=c,**best));search.append(dict(cid=cid,C=c,groups=list(groups),cuts=cuts))
        return min(choices,key=lambda x:(-x['f1'],x['C'],abs(x['threshold']),x['threshold']))
    if not nested:
        for cid in records:
            best=select(cid,ctx.groups);scored=ctx.logo(cid,best['C'],ctx.groups)
            rows=decorate(prediction_rows(scored,best['threshold']),scored,best['threshold'],ctx)
            model,key=ctx.fit(cid,best['C'],ctx.groups);model=dict(model,threshold=best['threshold'])
            target=ctx.directory/('selected_'+key+'_'+identity(best)[:12]+'.joblib')
            save_selected_model(target,model,best,key)
            results[cid]=dict(rows=rows,selection=best,model_path=str(target),model_sha256=file_digest(target))
    else:
        rows=[];control_rows=[]
        for held in ctx.groups:
            train=[g for g in ctx.groups if g!=held]
            choices=[select(cid,train) for cid in records]
            def rank(x):
                cfg=ctx.conditions[x['cid']]
                return (-x['f1'],x['cid']!='k1',cfg['k'],cfg['small_weight'],x['cid'],x['C'],abs(x['threshold']))
            chosen=min(choices,key=rank);control=next(x for x in choices if x['cid']=='k1')
            for selection,target in ((chosen,rows),(control,control_rows)):
                scored=ctx.score(selection['cid'],selection['C'],train,[held])
                target.extend(decorate(prediction_rows(scored,selection['threshold']),scored,selection['threshold'],ctx))
            folds.append(dict(held=held,chosen=chosen,control=control,inner_choices=choices));ctx.scored.clear()
            print('NESTED COMPLETE',plan['family'],held,flush=True)
        results={'k1':dict(rows=control_rows),'nested_selection':dict(rows=rows)}
    return dict(results=results,search=search,folds=folds,audit=ctx.audit,fits=ctx.fits,head_fits=ctx.head_fits,cache_hits=ctx.cache_hits)
