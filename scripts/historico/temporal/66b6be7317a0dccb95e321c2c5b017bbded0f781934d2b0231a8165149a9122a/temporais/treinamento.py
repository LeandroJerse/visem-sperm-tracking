"""Participant-separated temporal training with reusable fold provenance."""
from pathlib import Path
import hashlib,json
import sys
from importlib.metadata import version
import cv2,joblib,numpy as np
from scipy.optimize import linear_sum_assignment
from algoritmos.hibridos.individuos_temporal import fit_individual_filter,predict_record,proposals
from algoritmos.hibridos.features import assign,describe
from algoritmos.hibridos.proposals import overlap
from algoritmos.temporal.agregacao import aggregate
from scripts.temporais.frames import read_window,clear_cache,file_digest,DECODER_ID
from scripts.temporais.planos import ROOT,read,save,entry_rank
from scripts.temporais.executar import annotations
from scripts.temporais.cache_imagens import prepared_image


def fast_counts(truth,boxes,labels):
    """Same exclusive cardinality/IoU objective, only individual counts."""
    truth=np.asarray(truth,float).reshape(-1,5);boxes=np.asarray(boxes,float).reshape(-1,4);labels=np.asarray(labels)
    truth=truth[np.isin(truth[:,0],[0,2]),1:];boxes=boxes[np.isin(labels,[0,2])]
    tp=0
    if len(truth) and len(boxes):
        iou=overlap(truth,boxes);weights=np.where(iou>=.5,min(len(truth),len(boxes))+1+iou,0.)
        a,b=linear_sum_assignment(weights,maximize=True);tp=int(np.sum(weights[a,b]>0))
    return np.array([tp,len(boxes)-tp,len(truth)-tp],int)


def cut_candidates(score_arrays):
    nonempty=[np.asarray(s) for s in score_arrays if len(s)]
    if not nonempty:return [0.]
    values=np.concatenate(nonempty)
    if not np.isfinite(values).all():raise ValueError('nonfinite scores')
    return sorted(set([0.,float(np.nextafter(values.min(),-np.inf)),float(np.nextafter(values.max(),np.inf)),
                       *np.quantile(values,np.linspace(0,1,min(101,len(values)))).tolist()]))


def record_identity(reference,condition,samples):
    checked=set()
    for sample in samples:
        for kind in ('video','annotation'):
            path=sample[kind+'_path'];expected=sample[kind+'_sha256']
            if (path,expected) not in checked:
                if file_digest(path)!=expected:raise ValueError('training source changed')
                checked.add((path,expected))
    folders=('algoritmos/temporal','algoritmos/hibridos','algoritmos/classicos','scripts/temporais')
    code={p.relative_to(ROOT).as_posix():file_digest(p) for folder in folders for p in (ROOT/folder).glob('*.py')}
    environment=dict(python=sys.version,decoder=DECODER_ID,packages={p:version(p) for p in ('numpy','scipy','scikit-learn','opencv-python','scikit-image','joblib')})
    return dict(reference=reference,condition=condition,samples=samples,code=code,environment=environment)


def build_records(reference,conditions,samples,directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True);result={}
    for condition in conditions:
        payload=record_identity(reference,condition,samples)
        key=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest();path=directory/(key+'.joblib')
        if path.exists():
            meta=read(path.with_suffix('.json'))
            if file_digest(path)!=meta['sha256']:raise ValueError('record cache changed')
            result[condition['id']]=joblib.load(path);continue
        records=[]
        for i,sample in enumerate(samples):
            frames,local,indices=read_window(sample,condition['k'])
            if condition['k']==1:image=frames[local].copy()
            else:image,_=prepared_image(frames,local,condition,dict(video=sample['video_sha256'],indices=list(indices)))
            boxes=proposals(image,reference['config'],reference['loader']);features=describe(image,boxes)
            truth=np.asarray(annotations(sample)).reshape(-1,5);labels=assign(boxes,truth)
            covered=(overlap(truth[:,1:],boxes)>=.5).any(axis=1) if len(boxes) else np.zeros(len(truth),bool)
            proposal_audit=dict(proposals=len(boxes),ambiguous=int(np.sum(labels==-1)),background_relative=int(np.sum(labels==3)),
                                annotated_objects={str(c):int(np.sum(truth[:,0]==c)) for c in (0,1,2)},
                                covered_objects={str(c):int(np.sum(covered & (truth[:,0]==c))) for c in (0,1,2)})
            target=directory/(sample['id'].replace(':','_')+'.png')
            if not target.exists() and not cv2.imwrite(str(target),frames[local]):raise ValueError('target write failed')
            records.append(dict(id=sample['id'],group=sample['participant'],participant=sample['participant'],split=sample['split'],frame=sample['frame_index'],frame_index=sample['frame_index'],
                                boxes=boxes,features=features,labels=labels,annotations=truth,image_path=str(target),fingerprint=key,source_indices=indices,target_index=local,proposal_audit=proposal_audit))
            if i%30==0:print('TRAIN FEATURES',reference['family'],condition['id'],i+1,len(samples),flush=True)
        clear_cache()
        if record_identity(reference,condition,samples)!=payload:raise ValueError('sources or code changed during feature extraction')
        joblib.dump(records,path);save(path.with_suffix('.json'),dict(sha256=file_digest(path),inputs=payload));result[condition['id']]=records
    return result


class TrainingContext:
    def __init__(self,records,reference,options,directory,budget):
        self.records=records;self.reference=reference;self.options=options;self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True)
        self.budget=budget;self.fits=0;self.head_fits=0;self.cache_hits=0;self.groups=sorted({r['group'] for rows in records.values() for r in rows})
        if len(self.groups)!=9:raise ValueError('expected nine development participants')
        expected={r['id'] for r in next(iter(records.values()))}
        if any({r['id'] for r in rows}!=expected for rows in records.values()):raise ValueError('transform samples differ')
        self.models={};self.scored={};self.audit=[]
        self.code=file_digest(Path(__file__).resolve())+file_digest(ROOT/'algoritmos/hibridos/individuos_temporal.py')

    def fit(self,cid,c,groups):
        groups=tuple(sorted(groups));rows=[r for r in self.records[cid] if r['group'] in groups]
        if set(groups)!={r['group'] for r in rows}:raise ValueError('training group mismatch')
        options={**self.options,'C':c}
        identity=dict(cid=cid,options=options,groups=groups,records=rows[0]['fingerprint'],code=self.code)
        key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
        if key not in self.models:
            path=self.directory/(key+'.joblib')
            if path.exists():
                meta=read(path.with_suffix('.json'))
                if file_digest(path)!=meta['sha256']:raise ValueError('model cache changed')
                model=joblib.load(path)
                self.cache_hits+=1
            else:
                if self.fits>=self.budget:raise ValueError('fit budget exceeded')
                model=fit_individual_filter(rows,options,self.reference['family']);self.fits+=1
                self.head_fits+=1+int(model['classification'] is not None)
                model.update(config=self.reference['config'],source_loader=self.reference['loader'])
                model['runtime_hashes']={p.relative_to(ROOT).as_posix():file_digest(p) for folder in ('algoritmos/hibridos','algoritmos/classicos','algoritmos/temporal') for p in (ROOT/folder).glob('*.py')}
                model['runtime_versions']={p:version(p) for p in ('numpy','scipy','scikit-learn','opencv-python','scikit-image')}
                joblib.dump(model,path);save(path.with_suffix('.json'),dict(sha256=file_digest(path),identity=identity,counts=model['counts']))
                print('TEMPORAL FIT',self.reference['family'],self.fits,cid,c,len(groups),flush=True)
            self.models[key]=model
        return self.models[key],key

    def score(self,cid,c,groups,held):
        if set(groups)&set(held):raise ValueError('participant leakage')
        model,key=self.fit(cid,c,groups);out=[]
        for record in self.records[cid]:
            if record['group'] not in held:continue
            cache=(key,record['id'])
            if cache not in self.scored:
                # NMS sorts by descending score: removing below-cut boxes cannot
                # change which higher-score boxes survive; test this invariant.
                boxes,labels,scores=predict_record(record,model,threshold=-np.inf)
                self.scored[cache]=dict(record=record,boxes=boxes,labels=labels,scores=scores,label_semantics=model['label_semantics'])
            out.append(self.scored[cache])
        self.audit.append(dict(cid=cid,C=c,train=list(groups),held=list(held),model_key=key))
        return out

    def logo(self,cid,c,groups):
        return [row for held in groups for row in self.score(cid,c,[g for g in groups if g!=held],[held])]


def choose_cut(scored):
    cuts=cut_candidates([row['scores'] for row in scored]);trials=[]
    for cut in cuts:
        counts=np.zeros(3,dtype=int)
        for row in scored:
            keep=row['scores']>=cut
            counts+=fast_counts(row['record']['annotations'],row['boxes'][keep],row['labels'][keep])
        tp,fp,fn=map(int,counts);denom=2*tp+fp+fn;score=2*tp/denom if denom else -1.
        trials.append(dict(threshold=float(cut),tp=tp,fp=fp,fn=fn,f1=score))
    best=min(trials,key=lambda t:(-t['f1'],abs(t['threshold']),t['threshold']))
    return best,trials


def prediction_rows(scored,cut):
    result=[]
    for scored_row in scored:
        r=scored_row['record'];keep=scored_row['scores']>=cut
        result.append(dict(id=r['id'],participant=r['group'],frame_index=r['frame'],image_path=r['image_path'],annotations=r['annotations'].tolist(),
                           boxes=scored_row['boxes'][keep].tolist(),labels=scored_row['labels'][keep].tolist(),scores=scored_row['scores'][keep].tolist(),
                           label_semantics=scored_row['label_semantics'],source_indices=list(r['source_indices']),target_index=r['target_index']))
    return result


def fit_development(records: dict, plan: dict) -> dict:
    ctx=TrainingContext(records,plan['reference'],plan['options'],plan['model_directory'],plan.get('budget',300))
    results={};all_trials=[]
    for cid in records:
        choices=[]
        for c in (.1,1.,10.):
            scored=ctx.logo(cid,c,ctx.groups);best,cuts=choose_cut(scored)
            choices.append(dict(cid=cid,C=c,**best));all_trials.append(dict(cid=cid,C=c,cuts=cuts))
        best=min(choices,key=lambda t:(-t['f1'],t['C'],abs(t['threshold']),t['threshold']))
        rows=prediction_rows(ctx.logo(cid,best['C'],ctx.groups),best['threshold'])
        model,key=ctx.fit(cid,best['C'],ctx.groups);model=dict(model,threshold=best['threshold'])
        cut_hash=hashlib.sha256(repr(best['threshold']).encode()).hexdigest()[:12]
        target=Path(plan['model_directory'])/f'final_{cid}__{key[:16]}__{cut_hash}.joblib'
        if target.exists():
            if file_digest(target)!=read(target.with_suffix('.json'))['sha256']:raise ValueError('final artifact content changed')
            previous=joblib.load(target)
            if previous['threshold']!=model['threshold'] or previous['groups']!=model['groups'] or previous['options']!=model['options']:raise ValueError('final artifact identity mismatch')
        else:
            joblib.dump(model,target)
            save(target.with_suffix('.json'),dict(sha256=file_digest(target),training_model_key=key,threshold=best['threshold'],groups=model['groups'],options=model['options']))
        results[cid]=dict(selection=best,rows=rows,model_path=str(target),model_sha256=file_digest(target),training_counts=model['counts'])
    return dict(results=results,search=all_trials,audit=ctx.audit,fits=ctx.fits,head_fits=ctx.head_fits,cache_hits=ctx.cache_hits,
                proposal_audit={cid:[dict(id=r['id'],**r.get('proposal_audit',{})) for r in rows] for cid,rows in records.items()},scope='OOF_scores_with_apparent_cut_selection')


def validate_nested(records: dict, plan: dict) -> dict:
    ctx=TrainingContext(records,plan['reference'],plan['options'],plan['model_directory'],plan.get('budget',2000))
    selected=[];predictions=[];controls=[]
    for held in ctx.groups:
        train=[g for g in ctx.groups if g!=held];choices=[]
        for cid in records:
            for c in (.1,1.,10.):
                best,cuts=choose_cut(ctx.logo(cid,c,train));choices.append(dict(cid=cid,C=c,**best))
        chosen=min(choices,key=lambda t:entry_rank(t,plan['conditions']))
        base=min([r for r in choices if r['cid']=='k1'],key=lambda t:(-t['f1'],t['C'],abs(t['threshold'])))
        predictions+=prediction_rows(ctx.score(chosen['cid'],chosen['C'],train,[held]),chosen['threshold'])
        controls+=prediction_rows(ctx.score('k1',base['C'],train,[held]),base['threshold'])
        selected.append(dict(held=held,chosen=chosen,control=base,inner_choices=choices))
        # Disk cache preserves fold reuse; release scores from inner folds.
        ctx.scored.clear()
    return dict(rows=predictions,control_rows=controls,folds=selected,audit=ctx.audit,fits=ctx.fits,head_fits=ctx.head_fits,cache_hits=ctx.cache_hits,scope='nested_LOGO_shortlist_exploratory')
