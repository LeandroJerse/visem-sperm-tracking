"""Rebuild independent round0; keep algorithms and models out of results."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import cv2
import sklearn
import skimage
from scripts.limiarizacao.hibrido import read_manifest, load_sample
from algoritmos.hibridos.comum import classic_result
from algoritmos.hibridos.treinamento import training_record, select_model, evaluated_row, summarize
from scripts.analise.relatorio_hibridos_padrao import generate_report

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT/'scripts/limiarizacao/svm/manifest.json'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False, default=str)+'\n', encoding='utf-8')


def prepare(family):
    manifest, samples = read_manifest(MANIFEST)
    if any(s['split']=='test' for s in samples):
        raise ValueError('round0 does not consume final test data')
    if sum(s['split']=='train' for s in samples)!=133 or sum(s['split']=='validation' for s in samples)!=45:
        raise ValueError('unexpected reconstruction panel')
    sources = {str(s[k]):digest(s[k]) for s in samples for k in ('image','annotation')}
    baseline_path = ROOT/f'resultados/frame-to-frame/{family}_hibrido/diagnostico_propostas/plan.json'
    controls_path = ROOT/f'scripts/{family}/videos/plano_final.json'
    config = json.loads(baseline_path.read_text(encoding='utf-8'))['baseline']
    controls = json.loads(controls_path.read_text(encoding='utf-8'))['configuracoes']
    if len(controls)!=5:
        raise ValueError('expected five frozen classical references')
    code_paths = list((ROOT/'algoritmos/hibridos').glob('*.py'))+list((ROOT/'algoritmos/classicos').glob('*.py'))
    code_paths += [Path(__file__),ROOT/'scripts/analise/relatorio_hibridos_padrao.py',ROOT/'scripts/analise/avaliacao_individuos.py',ROOT/'scripts/analise/avaliacao_deteccao.py',ROOT/'scripts/limiarizacao/hibrido.py']
    code = {p.relative_to(ROOT).as_posix():digest(p) for p in code_paths}
    plan = {'family':family,'round':'round0','purpose':'Reconstruction after user deletion; independent pipelines and comparable F1 reports',
        'hypothesis':'Measure whether train-only SVM filtering/classification improves localization against native classical controls',
        'config':config,'controls':controls,'manifest':manifest,
        'source_plans':{str(p.relative_to(ROOT)):digest(p) for p in (baseline_path,controls_path,MANIFEST)},
        'options':[{'features':'compact','kernel':'linear','C':c} for c in (.1,1.,10.)],
        'thresholds':[-.5,0.,.5,1.], 'seed':42,
        'budget':{'training_frames':133,'validation_frames':45,'candidate_generators':1,'svm_fold_fits':6,'refits':1,'validation_conditions':6},
        'selection':'Max pooled individual OOF F1 on training groups only; exact ties retain grid order; no automatic final promotion',
        'exposure':'Previously observed data and generator configuration; exploratory comparison, not unseen test',
        'lineage':'New independent round0 reconstruction; deleted rounds1-5 not restored',
        'sources':sources,'code':code}
    return plan,samples


def execute(family):
    plan,samples = prepare(family)
    stamp='batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory=ROOT/f'resultados/frame-to-frame/{family}_hibrido/round0'/stamp
    model_dir=ROOT/f'algoritmos/hibridos/modelos/{family}/round0'/stamp
    directory.mkdir(parents=True,exist_ok=False)
    model_dir.mkdir(parents=True,exist_ok=False)
    save(directory/'plano.json',plan)
    status={'family':family,'round':'round0','status':'running','model':str(model_dir.relative_to(ROOT))}
    save(directory/'execucao.json',status)
    module=importlib.import_module('algoritmos.hibridos.'+family)
    records=[];panel=[];provenance=[]
    for index,sample in enumerate(samples):
        image,annotations,source=load_sample(sample);provenance.append(source)
        ann=np.array([[a.classe,a.x,a.y,a.largura,a.altura] for a in annotations],float).reshape(-1,5)
        if sample['split']=='train':
            records.append(training_record(image,module.generate_candidates(image,plan['config']),ann,sample))
        else:
            panel.append((sample,image,ann))
        if index%30==0:print(f'{family}: extraction {index}/{len(samples)}',flush=True)
    save(directory/'procedencia.json',provenance)
    joblib.dump(records,directory/'atributos_treino.joblib')
    model,best,trials,oof=select_model(records,module,plan['config'],plan['options'],plan['thresholds'])
    save(directory/'selecao_interna.json',trials)
    save(directory/'predicoes_oof.json',oof)
    joblib.dump(model,model_dir/'model.joblib')
    versions={'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}
    save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),'config':model['config'],
        'groups':model['groups'],'versions':versions,'code':plan['code'],'options':model['options'],
        'threshold':model['threshold'],'negative_policy':model['negative_policy'],'results':str(directory.relative_to(ROOT))})
    loaded=module.load_model(model_dir)
    results=[]
    for item in [*plan['controls'],None]:
        identity=item['id'] if item else 'SVM';rows=[];seconds=0.
        for sample,image,ann in panel:
            start=perf_counter()
            if item:
                native=classic_result(image,{'family':family,'classic':item},family)
                boxes=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in native.deteccoes],float).reshape(-1,4)
                labels=np.array([d.classe for d in native.deteccoes],int)
            else:
                boxes,labels,_=module.predict(image,loaded)
            seconds+=perf_counter()-start
            rows.append(evaluated_row({**sample,'annotations':ann},boxes,labels))
        save(directory/f'predicoes_{identity}.json',rows)
        # Independently read serialized geometry and rerun matching before certification.
        stored=json.loads((directory/f'predicoes_{identity}.json').read_text(encoding='utf-8'))
        checked=[evaluated_row({**r,'annotations':np.array(r['annotations']).reshape(-1,5)},np.array(r['boxes']).reshape(-1,4),r['labels']) for r in stored]
        if summarize(rows)!=summarize(checked):raise ValueError('serialized prediction audit failed')
        results.append({'id':identity,'kind':'classic' if item else 'hybrid','seconds':seconds,**summarize(rows)})
        print(f"{family}: {identity} F1={results[-1]['aggregate']['por_grupo']['individuos']['f1']:.6f}",flush=True)
    for path,expected in plan['sources'].items():
        if digest(path)!=expected:raise ValueError('original data changed: '+path)
    for path,expected in plan['code'].items():
        if digest(ROOT/path)!=expected:raise ValueError('code changed during execution: '+path)
    summary={'family':family,'round':'round0','evidence':'recomputed','verified':True,'results':results,
        'training':{'options':best['options'],'threshold':best['threshold'],'oof_f1':best['aggregate']['por_grupo']['individuos']['f1'],
        'counts':model['counts'],'missing_classes':model['missing_classes']}}
    save(directory/'resumo.json',summary)
    status.update(status='metrics_verified_report_pending',evaluations=len(panel)*len(results),originals_unchanged=True)
    save(directory/'execucao.json',status)
    generate_report(directory)
    status['status']='completed';save(directory/'execucao.json',status)
    print(str(directory),flush=True)
    return directory


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--algoritmo',choices=('limiarizacao','blobs','watershed'))
    parser.add_argument('--rodada',choices=('round0',),default='round0')
    parser.add_argument('--conferir',action='store_true')
    parser.add_argument('--somente-relatorio',type=Path)
    args=parser.parse_args()
    if args.somente_relatorio:
        if (args.somente_relatorio/'relatorio.pdf').exists():
            parser.error('PDF exists; preserve it before regenerating')
        print(generate_report(args.somente_relatorio));return
    if not args.algoritmo:parser.error('--algoritmo is required')
    if args.conferir:
        plan,_=prepare(args.algoritmo);print(json.dumps({'family':args.algoritmo,'budget':plan['budget'],'input_files':len(plan['sources'])}));return
    execute(args.algoritmo)


if __name__=='__main__':main()
