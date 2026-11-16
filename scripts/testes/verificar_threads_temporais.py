"""Check exact temporal pixels before changing only the video CPU budget."""
from time import perf_counter
import importlib
import cv2,numpy as np
from algoritmos.temporal.agregacao import aggregate
from scripts.temporais.frames import read_window,clear_cache
from scripts.temporais.planos import ROOT,read,save


def run():
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    samples=[next(s for s in inventory['samples'] if s['split']=='train' and s['participant']==g) for g in ('11','19','60')]
    results=[];old=cv2.getNumThreads()
    try:
        for sample in samples:
            frames,target,_=read_window(sample,9)
            for method in ('nlm','aligned_mean','aligned_median'):
                outputs={};seconds={}
                for threads in (2,4):
                    cv2.setNumThreads(threads);start=perf_counter()
                    outputs[threads]=aggregate(frames,target,dict(k=9,method=method))[0]
                    seconds[str(threads)]=perf_counter()-start
                exact=bool(np.array_equal(outputs[2],outputs[4]))
                results.append(dict(sample=sample['id'],method=method,k=9,exact=exact,seconds=seconds))
                print(results[-1],flush=True)
                if not exact:raise ValueError('thread count changed output pixels')
    finally:
        cv2.setNumThreads(old);clear_cache()
    save(ROOT/'analise/verificacao_threads_temporais.json',dict(comparisons=results,scope='development pixel equivalence; concurrent timings are indicative, not an isolated benchmark'))


def verify_detectors():
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    references=read(ROOT/'analise/referencias_temporais_20261018.json');results=[];old=cv2.getNumThreads()
    try:
        for group in ('11','19','60'):
            sample=next(s for s in inventory['samples'] if s['split']=='train' and s['participant']==group)
            frames,target,_=read_window(sample,1)
            for key,entry in references.items():
                reference=entry['reference'];module=importlib.import_module('scripts.temporais.'+reference['family'])
                loaded=module.load_reference(reference);outputs={}
                cfg=dict(k=1,method='mean',family=reference['family'],variant=reference['variant'],reference_id=reference['id'])
                for threads in (2,4):
                    cv2.setNumThreads(threads);outputs[threads]=module.predict_window(frames,target,loaded,cfg)
                for field in ('boxes','labels','scores'):
                    if not np.array_equal(outputs[2][field],outputs[4][field]):raise ValueError((key,sample['id'],field))
                results.append(dict(track=key,sample=sample['id'],exact=True))
    finally:cv2.setNumThreads(old);clear_cache()
    path=ROOT/'analise/verificacao_threads_temporais.json';data=read(path);data['detectors']=results;save(path,data)
    print('Native detector comparisons:',len(results),flush=True)


if __name__=='__main__':run();verify_detectors()
