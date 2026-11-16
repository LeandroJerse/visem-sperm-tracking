"""Bounded live-data equivalence check for frozen isolated inference."""
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from algoritmos.temporal.agregacao import aggregate
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import read_window,file_digest,clear_cache
from scripts.temporais.painel import FrozenPredictor
from scripts.pequenos.snapshot import create_snapshot


def main():
    index=read(ROOT/'resultados/ciclo_pequenos_20261019.json');results=[]
    folder=ROOT/'tmp/pequenos_equivalencia';folder.mkdir(exist_ok=True)
    for key,path in index['plans'].items():
        plan=read(path);snapshot=create_snapshot(plan['historical_provenance'])
        runtime=FrozenPredictor(plan['reference'],plan['models'])
        sample=next(s for s in plan['samples'] if s['participant']=='15')
        for cfg in plan['conditions']:
            frames,local,indices=read_window(sample,cfg['k'])
            expected=runtime(frames,local,cfg);prepared,_=aggregate(frames,local,cfg)
            image=folder/(key+'_'+cfg['id']+'.png');cv2.imencode('.png',prepared)[1].tofile(image)
            request=dict(snapshot=snapshot,family=plan['family'],config=plan['reference']['config'],
                         environment=plan['historical_provenance']['environment'],
                         model=plan['models'].get(cfg['id']),images=[dict(id=sample['id'],path=str(image),sha256=file_digest(image))])
            req=image.with_suffix('.request.json');out=image.with_suffix('.output.json');save(req,request)
            subprocess.run([sys.executable,str(ROOT/'scripts/pequenos/controle_historico.py'),'--request',str(req),'--output',str(out)],check=True)
            actual=read(out)[0]
            for field in ('boxes','labels','scores'):
                if expected[field] is None:assert actual[field] is None
                else:assert np.array_equal(np.asarray(expected[field]),np.asarray(actual[field]).reshape(np.asarray(expected[field]).shape)),(key,cfg['id'],field)
            assert actual['label_semantics']==expected['label_semantics']
            results.append(dict(track=key,condition=cfg['id'],sample=sample['id'],exact=True))
            print('EXACT',key,cfg['id'],flush=True)
        clear_cache()
    save(ROOT/'analise/verificacao_pequenos_controles.json',dict(cases=results,scope='one_development_frame_per_condition_not_full_dataset'))

if __name__=='__main__':main()
