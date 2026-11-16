"""Approved rounds 1–5: independent family plans, execution and saved reports."""
import argparse,copy,shutil,sys,subprocess
from pathlib import Path
from time import perf_counter
import cv2,joblib,numpy as np
from threadpoolctl import threadpool_limits
from algoritmos.classicos.pequenos import profiles
from algoritmos.hibridos.individuos_temporal import predict_record
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest
from scripts.temporais.executar import stamp
from scripts.pequenos.planos import TRAIN_GROUPS,validate_plan
from scripts.pequenos.registros import build_records,source_hashes,classic_output,identity
from scripts.pequenos.selecao import shortlist
from scripts.pequenos.treinamento import run_training,decorate
from scripts.pequenos.diagnostico import stage_coverage,case_audit
from scripts.pequenos.snapshot import create_snapshot
from scripts.analise.avaliacao_temporal import evaluate_predictions,paired_bootstrap
from scripts.analise.imagens_temporais import generate_gallery

INDEX=ROOT/'resultados/ciclo_pequenos_20261019.json'


def score(trial):return trial['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0.


def conditions_for(number,base,previous):
    def condition(cid,profile=None,scale=1.,input_id='k1',weight=1):
        temporal=next(c for c in base['conditions'] if c['id']==input_id)
        return dict(id=cid,profile=profile,box_scale=scale,input_id=input_id,k=temporal['k'],method=temporal['method'],small_weight=weight)
    control=condition('k1')
    if number==1:return [control]+[condition(f'r1c{i:02d}',p) for i,p in enumerate(profiles(base['family']),1)]
    trials=previous['trials'];by_id={r['id']:r for r in trials}
    if number in (2,3):
        leaders=shortlist([dict(id=r['id'],**r['proposal_totals']) for r in trials],2 if number==2 else 3)
        if number==3:return [control]+[by_id[c]['condition'] for c in leaders]
        return [control]+[condition(f'r2c{i*3+j+1:02d}',by_id[c]['condition']['profile'],s) for i,c in enumerate(leaders) for j,s in enumerate((1.,.75,.9))]
    if number==4:
        candidates=[r for r in trials if r['id']!='k1']
        winner=min(candidates,key=lambda r:(-score(r),r['id']))['condition'] if candidates else control
        inputs=list(dict.fromkeys(['k1',base['frozen_winner']]))
        proposal_conditions=[control]+([winner] if winner['profile'] is not None else [])
        result=[]
        for p in proposal_conditions:
            for input_id in inputs:
                for weight in ((1,2) if base['variant']=='hibrido' else (1,)):
                    cid='k1' if p['profile'] is None and input_id=='k1' and weight==1 else f'r4c{len(result):02d}'
                    result.append(condition(cid,p['profile'],p['box_scale'],input_id,weight))
        return result
    if number==5:
        candidates=sorted([r for r in trials if r['id']!='k1'],key=lambda r:(-score(r),r['condition']['k'],r['condition']['small_weight'],r['id']))[:3]
        return [control]+[r['condition'] for r in candidates]
    raise ValueError('unapproved round')


def validate_cycle_plan(plan):
    n=plan.get('round')
    if n not in range(1,6):raise ValueError('unapproved round')
    limits={1:7,2:8,3:4,4:8,5:4};conditions=plan['conditions']
    if not 1<=len(conditions)<=limits[n] or len({c['id'] for c in conditions})!=len(conditions) or conditions[0]['id']!='k1':raise ValueError('invalid conditions')
    samples=plan['samples']
    if len(samples)!=133 or {str(s['participant']) for s in samples}!=TRAIN_GROUPS or any(s['split']!='train' for s in samples):raise ValueError('invalid development inventory')
    for c in conditions:
        if c['profile'] is not None and c['profile'] not in profiles(plan['family']):raise ValueError('mixed or unknown profile')
        if c['box_scale'] not in (1.,.75,.9) or c['small_weight'] not in (1,2):raise ValueError('invalid contrast')
    for path,h in plan['source_files'].items():
        if file_digest(path)!=h:raise ValueError('input provenance changed')


def plan_round(key,number,index):
    base=read(index['plans'][key]);validate_plan(base)
    parent=Path(index['rounds'][key+f'/round{number-1}'])
    previous=read(parent/'resumo.json') if number>1 else None
    conditions=conditions_for(number,base,previous)
    sources=[Path(index['plans'][key]),parent/'resumo.json',ROOT/'analise/plano_pequenos_20261019.md',ROOT/'analise/desenho_pequenos_20261019.md']
    root0=Path(index['rounds'][key+'/round0'])
    sources.extend(sorted(root0.glob('predicoes_*.json')));sources.extend(sorted(root0.glob('pedido_*.json')))
    model_dir=ROOT/'algoritmos/hibridos/modelos'/base['family']/'pequenos/cycle_20261019'/f'round{number}'
    options=joblib.load(base['models']['k1']['model_file'])['options'] if base['variant']=='hibrido' else {}
    scope='development_frozen_filter_transfer_NOT_OOF' if number<3 else ('nested_LOGO_shortlist_exploratory' if number==5 else 'OOF_apparent_C_and_cut_selection')
    if base['variant']=='classico':scope='development_classic_exploratory' if number<5 else 'nested_selection_classic_exploratory'
    plan=dict(cycle_id=base['cycle_id'],family=base['family'],variant=base['variant'],round=number,reference=base['reference'],samples=base['samples'],conditions=conditions,
        options=options,model_directory=str(model_dir),fit_budget=2000 if number==5 else 28*len(conditions),
        seed=42,evaluation_scope=scope,criterion='grouped_individuals_0_2_iou_0.5',
        source_files={str(p):file_digest(p) for p in sources},code=source_hashes(),
        parent_batch=str(parent),hypothesis={1:'Novas propostas da mesma família recuperam indivíduos pequenos.',2:'Geometria mais justa altera cobertura e IoU, mantendo propostas.',3:'Reajuste do SVM por participante recupera propostas válidas.',4:'Contraste fatorial de propostas, entrada temporal e peso dos pequenos.',5:'Avaliação externa LOGO do procedimento de seleção, com ajuste interno.'}[number])
    validate_cycle_plan(plan)
    return plan,base


def native_rows(records,model=None):
    rows=[]
    for r in records:
        if model is None:
            boxes,labels=classic_output(r['boxes'],r['native_labels'],r['legacy_count']);scores=None;semantics='native_classes'
            stages=dict(proposals=r['boxes'].tolist(),classified_individuals=r['boxes'][np.isin(r['native_labels'],[0,2])].tolist(),individual_output=boxes[np.isin(labels,[0,2])].tolist())
        else:
            boxes,labels,scores=predict_record(r,model);semantics=model['label_semantics'];stages=None
        row=dict(id=r['id'],participant=r['group'],frame_index=r['frame'],image_path=r['image_path'],annotations=r['annotations'].tolist(),boxes=boxes.tolist(),labels=labels.tolist(),scores=None if scores is None else scores.tolist(),label_semantics=semantics)
        if model is not None:decorate([row],[dict(record=r,model=model)],model['threshold'],None)
        else:row.update(stages=stages,stage_coverage=stage_coverage(row['annotations'],stages),case_audit=case_audit(row['annotations'],stages,row['boxes'],row['labels'],semantics))
        rows.append(row)
    return rows


def transfer_rows(records,base,batch,cid):
    request=dict(snapshot=create_snapshot(base['historical_provenance']),environment=base['historical_provenance']['environment'],
        family=base['family'],config=base['reference']['config'],model=base['models']['k1'],
        images=[dict(id=r['id'],path=r['input_path'],sha256=file_digest(r['input_path']),boxes=r['boxes'].tolist()) for r in records])
    req=batch/f'pedido_{cid}.json';out=batch/f'inferencia_{cid}.json';save(req,request)
    subprocess.run([sys.executable,str(ROOT/'scripts/pequenos/controle_historico.py'),'--request',str(req),'--output',str(out)],check=True)
    rows=read(out)
    if [r['id'] for r in rows]!=[r['id'] for r in records]:raise ValueError('historical worker inventory changed')
    for row,record in zip(rows,records):
        truth=record['annotations'].tolist();row.update(participant=record['group'],frame_index=record['frame'],image_path=record['image_path'],annotations=truth,
            stage_coverage=stage_coverage(truth,row['stages']),case_audit=case_audit(truth,row['stages'],row['boxes'],row['labels'],row['label_semantics']))
    return rows


def finish(batch,plan,records,predictions,times,training=None,invalid=None):
    from scripts.analise.relatorio_pequenos_ciclo import report_batch
    trials=[];bootstrap=[]
    for cid,rows in predictions.items():
        if len(rows)!=133 or {r['id'] for r in rows}!={s['id'] for s in plan['samples']}:raise ValueError('incomplete predictions')
        save(batch/f'predicoes_{cid}.json',rows)
        summary=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows});totals={}
        for row in rows:
            for stage,classes in row['stage_coverage'].items():
                dest=totals.setdefault(stage,{str(c):dict(annotations=0,covered=0) for c in (0,2)})
                for c,counts in classes.items():
                    for name,value in counts.items():dest[c][name]+=value
        cfg=next((c for c in plan['conditions'] if c['id']==cid),dict(id=cid,k=0,profile=None,box_scale=1,small_weight=1))
        rs=records.get(cid,[]);proposal_totals={key:sum(r['proposal_audit'][key] for r in rs) if rs else None for key in ('proposals','covered','small')}
        trials.append(dict(id=cid,condition=cfg,summary=summary,stages=totals,proposal_totals=proposal_totals,seconds=times.get(cid,0)))
        for g,s in summary['by_participant'].items():bootstrap.append(dict(config_id=cid,participant=g,**s['por_grupo']['individuos']))
    result=dict(trials=trials,bootstrap=paired_bootstrap(bootstrap,'k1'),invalid=invalid or {},scope=plan['evaluation_scope'],
                fits=training['fits'] if training else 0,analysis=plan['hypothesis'])
    save(batch/'resumo.json',result)
    gallery=generate_gallery(batch);content=gallery.read_text(encoding='utf-8').replace('Comparações temporais',f"Pequenos round{plan['round']}").replace('detecções temporais',f"detecções - pequenos round{plan['round']}");gallery.write_text(content,encoding='utf-8')
    report_batch(batch)
    save(batch/'execucao.json',dict(status='computed_pending_visual_audit',fits=result['fits'],conditions=len(trials),samples=133,inferences=sum(len(r) for r in predictions.values()),invalid=invalid or {}))


def execute(key,number,index):
    plan,base=plan_round(key,number,index)
    branch=plan['family']+('_hibrido' if plan['variant']=='hibrido' else '')+'_pequenos'
    batch=ROOT/'resultados/frame-to-frame'/branch/f'round{number}'/stamp();batch.mkdir(parents=True)
    for name,h in plan['code'].items():
        prefix='algoritmos/hibridos/historico/pequenos_ciclo' if name.startswith('algoritmos/') else 'scripts/historico/pequenos_ciclo'
        dest=ROOT/prefix/h/name;dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():shutil.copy2(ROOT/name,dest)
        elif file_digest(dest)!=h:raise ValueError('archive changed')
    save(batch/'plano.json',plan);save(batch/'execucao.json',dict(status='running'))
    records={};invalid={};times={};predictions={};training=None
    try:
        for cfg in plan['conditions']:
            start=perf_counter()
            try:records[cfg['id']]=build_records(base,index['rounds'][key+'/round0'],cfg)
            except ValueError as exc:
                if cfg['id']=='k1' or 'candidate budget' not in str(exc):raise
                invalid[cfg['id']]=str(exc);continue
            times[cfg['id']]=perf_counter()-start
        if number>=3 and plan['variant']=='hibrido':
            active={**plan,'conditions':[c for c in plan['conditions'] if c['id'] in records]}
            training=run_training(records,active,nested=number==5)
            predictions={cid:r['rows'] for cid,r in training['results'].items()}
            save(batch/'treinamento.json',{**training,'results':{cid:{k:v for k,v in r.items() if k!='rows'} for cid,r in training['results'].items()}})
        else:
            predictions={cid:transfer_rows(rs,base,batch,cid) if plan['variant']=='hibrido' else native_rows(rs) for cid,rs in records.items()}
            if number==5:
                selected=[];folds=[]
                for held in sorted(TRAIN_GROUPS):
                    candidates=[]
                    for cid,rows in predictions.items():
                        inner=[r for r in rows if r['participant']!=held];s=evaluate_predictions(inner,{r['id']:r['annotations'] for r in inner})
                        cfg=next(c for c in plan['conditions'] if c['id']==cid)
                        candidates.append((-(s['aggregate']['por_grupo']['individuos']['f1'] or 0),cid!='k1',cfg['k'],cid))
                    chosen=min(candidates)[3];selected.extend(r for r in predictions[chosen] if r['participant']==held);folds.append(dict(held=held,chosen=chosen,inner_choices=candidates))
                predictions={'k1':predictions['k1'],'nested_selection':selected};save(batch/'selecao_aninhada.json',folds)
        if number in (1,2):
            frozen=read(Path(index['rounds'][key+'/round0'])/'predicoes_k1.json')
            for actual,expected in zip(predictions['k1'],frozen):
                for name in ('id','boxes','labels','scores','label_semantics'):
                    if actual[name]!=expected[name]:raise ValueError('k1 control not reproduced: '+name)
        validate_cycle_plan(plan)
        if source_hashes()!=plan['code']:raise ValueError('code changed during execution')
        finish(batch,plan,records,predictions,times,training,invalid)
    except Exception as exc:
        save(batch/'execucao.json',dict(status='failed',error=repr(exc)));raise
    return batch


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--through',type=int,default=5,choices=range(1,6));args=parser.parse_args()
    cv2.setNumThreads(4)
    with threadpool_limits(limits=1):
        index=read(INDEX)
        for number in range(1,args.through+1):
            for key in index['plans']:
                label=key+f'/round{number}'
                if label in index['rounds']:continue
                batch=execute(key,number,index);index['rounds'][label]=str(batch);index['status']=f'round{number}_running';save(INDEX,index)
                print('DONE',label,str(batch),flush=True)
        index['status']=f'round{args.through}_computed_pending_audit';save(INDEX,index)

if __name__=='__main__':main()
