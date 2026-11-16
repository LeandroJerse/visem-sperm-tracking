"""Freeze and reproduce the round4 training-selected ensemble on all 45 frames."""
import time
import numpy as np
from scripts.hibridos.experiment import OUT, read, write, digest, samples, load_sample, evaluation_row, summarize
from scripts.analise.historico_hibridos.fusao_v2 import load_ensemble, predict_ensemble
from scripts.analise.estatisticas_hibridos_v2 import paired_difference


def freeze():
    directory=OUT/'round5/fusao';directory.mkdir(exist_ok=False)
    winner=read(OUT/'round4/fusion_winner.json')
    recipe={k:winner[k] for k in ('priorities','minimum_support','nms')}
    recipe['model_sha256']={f:digest(OUT/'round5'/f/'model.joblib') for f in recipe['priorities']}
    recipe['selection']='F1 fora do fold nos participantes de treino; regra congelada no round4.'
    write(directory/'fusion.json',recipe);models,recipe=load_ensemble(directory)
    previous=read(OUT/'round4/fusao'/winner['id']/'predictions.json')
    rows=[]
    for sample in [s for s in samples() if s['split']=='validation']:
        image,ann,_=load_sample(sample);start=time.perf_counter()
        boxes,labels,scores=predict_ensemble(image,models,recipe)
        row=evaluation_row(sample,ann,boxes,labels,time.perf_counter()-start)
        old=next(r for r in previous if (r['video_id'],r['frame'])==(sample['video_id'],sample['frame']))
        for key in ('boxes','labels','evaluation'):
            if row[key]!=old[key]:raise ValueError('ensemble differs from frozen predictions')
        row['scores']=scores.tolist();rows.append(row)
    summary={**winner,**summarize(rows),'variant':'frozen','timing_scope':'Measured end-to-end inference of all three models and fusion.'}
    write(directory/'predictions.json',rows);write(directory/'summary.json',summary)
    whole=read(OUT/'round5/summary.json');whole['results'].append(summary);whole['winners']['fusao']=summary
    write(OUT/'round5/summary.json',whole)
    comparisons=read(OUT/'round5/comparisons.json')
    best=max(read(OUT/'round0/summary.json')['results'],key=lambda r:r['aggregate']['por_grupo']['individuos']['f1'])
    counts=lambda r:{g:v['por_grupo']['individuos'] for g,v in r['by_video'].items()}
    comparisons['fusao']={'against_best_classic':{'reference':best['family']+'/'+best['id'],**paired_difference(counts(summary),counts(best))}}
    write(OUT/'round5/comparisons.json',comparisons)
    write(directory/'verification.json',{'frames_identical':len(rows),'models':recipe['model_sha256'],'status':'passed'})


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--historical',action='store_true')
    if not parser.parse_args().historical:parser.error('Historical reproduction only; fusion is not an active algorithm')
    freeze()
