"""Verify frozen blobs references only on synthetic scenes, without fitting."""
import json
from pathlib import Path
import cv2
import numpy as np
from algoritmos.hibridos import blobs_recuperacao, blobs_classe0
from algoritmos.hibridos.comum import classic_result
from scripts.temporais.frames import file_digest
from scripts.temporais.blobs import config_digest,load_reference,predict_window


def verify(root: Path) -> dict:
    plan=json.loads((root/'scripts/blobs/videos/plano_final.json').read_text(encoding='utf-8'))
    item=next(c for c in plan['configuracoes'] if c['id']=='s052')
    classic={'family':'blobs','classic':item}
    refs=[dict(id='historical/classic/s052',family='blobs',variant='classico',
               loader='native_classic',config=classic,config_sha256=config_digest(classic))]
    for identifier,module in [('s000',blobs_recuperacao),('s002',blobs_classe0)]:
        directory=root/'algoritmos/hibridos/modelos/blobs/classe0/batch__20261006T172901590925Z'/identifier
        metadata=json.loads((directory/'model.json').read_text(encoding='utf-8'))
        refs.append(dict(id='historical/20261006T172901590925Z/'+identifier,family='blobs',variant='hibrido',
               loader=module.__name__,config=metadata['config'],
               config_sha256=config_digest(metadata['config']),model_path=str(directory),
               model_sha256=metadata['sha256'],metadata_sha256=file_digest(directory/'model.json')))
    images=[]
    for background in [0,40,100]:
        image=np.full((160,200,3),background,np.uint8)
        for x,y,r in [(20,20,2),(60,60,4),(100,100,7),(160,60,10)]:
            cv2.circle(image,(x,y),r,(230,230,230),-1)
        images.extend([image,255-image])
    images.append(np.zeros((160,200,3),np.uint8))
    rows=[]
    for ref in refs:
        loaded=load_reference(ref)
        for index,image in enumerate(images):
            cfg=dict(family='blobs',variant=ref['variant'],reference_id=ref['id'],k=1,method='mean')
            result=predict_window([image],0,loaded,cfg)
            if ref['variant']=='hibrido':
                module=blobs_classe0 if ref['loader'].endswith('blobs_classe0') else blobs_recuperacao
                expected=module.predict(image,loaded['_model'])
            else:
                direct=classic_result(image,ref['config'],'blobs')
                expected=(np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in direct.deteccoes]).reshape(-1,4),
                          np.array([int(d.classe) for d in direct.deteccoes]),None)
            for field,value in zip(('boxes','labels','scores'),expected):
                if value is None:
                    assert result[field] is None
                else:np.testing.assert_array_equal(result[field],value)
            rows.append(dict(reference=ref['id'],scene=index,detections=len(result['boxes']),exact_equal=True,label_semantics=result['label_semantics']))
    return dict(status='passed',scope='synthetic compatibility only; no baseline selection or F1 measurement',
                references=refs,checks=rows)


if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    result=verify(root)
    output=root/'analise/verificacao_temporal_blobs.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(status=result['status'],checks=len(result['checks']),
                         detections=[r['detections'] for r in result['checks']],output=str(output))))
