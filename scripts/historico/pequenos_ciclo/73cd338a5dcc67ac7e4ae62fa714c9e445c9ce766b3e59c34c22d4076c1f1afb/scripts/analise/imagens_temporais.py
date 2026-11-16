"""Saved-box galleries with original target pixels and independent filters."""
import html,json
from pathlib import Path
import cv2
import numpy as np
from scripts.temporais.planos import read,save

COLORS={0:(80,210,40),1:(30,90,240),2:(240,180,40)}


def comparison(image,row,title):
    panels=[]
    for side,boxes,labels in [('ANOTACOES',[a[1:] for a in row['annotations']],[int(a[0]) for a in row['annotations']]),
                              ('DETECCOES',row['boxes'],row['labels'])]:
        panel=image.copy()
        for box,label in zip(boxes,labels):
            x,y,w,h=map(lambda v:int(round(v)),box)
            cv2.rectangle(panel,(x,y),(x+w,y+h),COLORS[int(label)],1)
        panel=cv2.copyMakeBorder(panel,36,0,0,0,cv2.BORDER_CONSTANT,value=(25,25,25))
        cv2.putText(panel,side+' '+title,(8,14),cv2.FONT_HERSHEY_SIMPLEX,.46,(255,255,255),1)
        legend=('Verde: individuo 0/2; sem classificacao do subtipo' if side=='DETECCOES' and row.get('label_semantics')=='individual_only'
                else '0 verde (normal) | 1 vermelho (aglomerado) | 2 azul (pequeno)')
        cv2.putText(panel,legend,(8,30),cv2.FONT_HERSHEY_SIMPLEX,.38,(220,220,220),1)
        panels.append(panel)
    return np.hstack(panels)


def generate_gallery(batch: Path) -> Path:
    batch=Path(batch);output=batch/'imagens';output.mkdir(exist_ok=True);cards=[]
    for path in sorted(batch.glob('predicoes_*.json')):
        cid=path.stem[len('predicoes_'):]
        for row in read(path):
            if row.get('visual_sample') is False:continue
            source=cv2.imdecode(np.fromfile(row['image_path'],dtype=np.uint8),cv2.IMREAD_COLOR)
            if source is None:raise ValueError('missing saved target pixels')
            relative=Path(cid)/(row['id'].replace(':','_')+'.png')
            destination=output/relative;destination.parent.mkdir(exist_ok=True)
            label=cid+(' | individuos sem subtipo' if row.get('label_semantics')=='individual_only' else '')
            ok,encoded=cv2.imencode('.png',comparison(source,row,label))
            if not ok:raise ValueError('image write failed')
            encoded.tofile(destination)
            cards.append(dict(config=cid,participant=row['participant'],frame=row['frame_index'],src=relative.as_posix()))
    payload=json.dumps(cards).replace('<','\\u003c')
    page='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Comparações temporais</title>
<style>body{font:16px system-ui;margin:24px;background:#f1f5f7;color:#163947}select{padding:10px;margin:8px}img{max-width:100%;background:white}section{margin:20px 0}</style>
<h1>Anotações e detecções temporais</h1><p>Classes: 0 verde, 1 vermelho, 2 azul. Binários não distinguem 0/2. F1 principal: indivíduos agrupados.</p>
Configuração <select id="config"></select> Participante <select id="participant"></select> Quadro <select id="frame"></select><div id="cards"></div>
<script>const data=PAYLOAD;for(const key of ['config','participant','frame']){const el=document.getElementById(key);el.add(new Option('Todos',''));[...new Set(data.map(x=>String(x[key])))].sort().forEach(x=>el.add(new Option(x,x)));el.onchange=show;}function show(){let found=data.filter(x=>['config','participant','frame'].every(k=>!document.getElementById(k).value||String(x[k])===document.getElementById(k).value));document.getElementById('cards').innerHTML=found.map(x=>`<section><p>${x.config} | vídeo ${x.participant} | quadro ${x.frame}</p><img loading="lazy" src="${x.src}"></section>`).join('')}show();</script>'''.replace('PAYLOAD',payload)
    (output/'index.html').write_text(page,encoding='utf-8');save(output/'manifesto.json',cards)
    return output/'index.html'
