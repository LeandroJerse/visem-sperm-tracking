"""Compare saved watershed controls directly and through k=1, without fitting."""
import importlib
import cv2,numpy as np
from algoritmos.hibridos.comum import classic_result
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.watershed import load_reference,predict_window


def verify():
    references=read(ROOT/'analise/referencias_temporais_20261018.json');checks=[]
    for variant in ('classico','hibrido'):
        ref=load_reference(references['watershed_'+variant]['reference'])
        for index in range(7):
            image=np.full((160,200,3),(index//2)*35,np.uint8)
            if index<6:
                for x,y,radius in [(20,20,2),(60,60,4),(100,100,7),(160,60,10)]:cv2.circle(image,(x,y),radius,(235,235,235),-1)
                if index%2:image=255-image
            cfg=dict(k=1,method='mean',family='watershed',variant=variant,reference_id=ref['id'])
            actual=predict_window([image],0,ref,cfg)
            if variant=='hibrido':expected=importlib.import_module(ref['loader']).predict(image,ref['_model'])
            else:
                direct=classic_result(image,ref['config'],'watershed')
                expected=(np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in direct.deteccoes]).reshape(-1,4),np.array([int(d.classe) for d in direct.deteccoes]),None)
            for field,value in zip(('boxes','labels','scores'),expected):
                if value is None:assert actual[field] is None
                else:np.testing.assert_array_equal(actual[field],value)
            checks.append(dict(variant=variant,scene=index,exact_equal=True,detections=len(actual['boxes'])))
    save(ROOT/'analise/verificacao_temporal_watershed.json',dict(status='passed',scope='synthetic k1 compatibility, not scientific F1 validation',checks=checks))
    print('PASS',len(checks),'exact comparisons')

if __name__=='__main__':verify()
