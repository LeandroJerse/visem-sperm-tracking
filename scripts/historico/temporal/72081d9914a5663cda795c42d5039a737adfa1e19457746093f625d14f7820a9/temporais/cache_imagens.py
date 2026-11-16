"""Lossless prepared-image cache shared only when temporal inputs are identical."""
import hashlib,json
from pathlib import Path
import cv2,numpy as np
from algoritmos.temporal.agregacao import aggregate,validate_config
from scripts.temporais.frames import file_digest,DECODER_ID
from scripts.temporais.planos import ROOT,read,save


def prepared_image(frames,target,condition,source,directory=None):
    cfg=validate_config(condition)
    transform={k:cfg[k] for k in ('k','method','polarity','flow','nlm')}
    identity=dict(transform=transform,target=target,source=source,decoder=DECODER_ID,
                  implementation=file_digest(ROOT/'algoritmos/temporal/agregacao.py'),
                  pixels=[hashlib.sha256(np.ascontiguousarray(frame).tobytes()).hexdigest() for frame in frames])
    key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    directory=Path(directory) if directory else ROOT/'resultados/conferencia_temporal/cache_imagens'
    path=directory/(key+'.png');meta=directory/(key+'.json')
    if path.exists() and meta.exists():
        saved=read(meta)
        if file_digest(path)!=saved['sha256'] or saved['identity']!=identity:raise ValueError('prepared cache changed')
        image=cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_COLOR)
        if image is None or image.shape!=frames[target].shape:raise ValueError('invalid cached image')
        return image,dict(cache_hit=True,key=key,diagnostic=saved['diagnostic'])
    image,diagnostic=aggregate(frames,target,condition);directory.mkdir(parents=True,exist_ok=True)
    ok,encoded=cv2.imencode('.png',image)
    if not ok:raise ValueError('image encoding failed')
    encoded.tofile(path);save(meta,dict(identity=identity,sha256=file_digest(path),diagnostic=diagnostic))
    return image,dict(cache_hit=False,key=key,diagnostic=diagnostic)


def predict_prepared(module,image,reference,condition):
    """The native adapter receives one already prepared image, without re-fusion."""
    result=module.predict_window([image],0,reference,{**condition,'k':1,'method':'mean'})
    result['prepared_transform']=validate_config(condition)
    return result
