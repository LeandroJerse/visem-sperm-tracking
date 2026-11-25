"""Join existing round1 galleries and videos without detection or training."""
import json
import os
from pathlib import Path
from urllib.parse import quote

from scripts.modernos.yolo.dataset import read
from scripts.modernos.yolo.executar_round1 import INDEX


def generate(index_path: Path = INDEX) -> Path:
    index = read(index_path)
    output = index_path.parent
    if not index.get('freeze'):
        raise ValueError('round1 decision is not frozen')
    panels = {'r1c01': index['control']['panels']}
    for condition in ('r1c02', 'r1c03'):
        panels[condition] = index['conditions'][condition]['panels']
        if set(panels[condition]) != {'selection_images', 'selection', 'final'}:
            raise ValueError('round1 panels are incomplete')

    def link(path):
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(path)
        return quote(Path(os.path.relpath(path, output)).as_posix(), safe='/')

    cards, videos = [], []
    for condition, phases in panels.items():
        for phase, location in phases.items():
            batch = Path(location)
            confidence = read(batch / 'congelamento.json')['confidence']
            for card in read(batch / 'imagens/manifesto.json'):
                if card['config'] != 'yolo':
                    continue  # Raw confidence candidates are not frozen predictions.
                cards.append(dict(condition=condition, phase=phase, participant=str(card['participant']),
                                  frame=card['frame'], confidence=confidence,
                                  src=link(batch / 'imagens' / card['src'])))
            for media in read(batch / 'midias.json'):
                path = Path(media['path'])
                videos.append(dict(condition=condition, phase=phase, participant=path.stem.rsplit('_', 1)[-1],
                                   frames=media['frames'], src=link(path)))
    payload = json.dumps(dict(cards=cards, videos=videos, winner=index['freeze']['winner']), ensure_ascii=False).replace('<', '\\u003c')
    page = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>YOLO round1 — inspeção</title><style>
body{font:16px system-ui;margin:24px auto;padding:0 18px;max-width:1320px;background:#f3f5f6;color:#172f38}
label{display:inline-block;margin:8px 16px 8px 0}select{display:block;padding:8px;min-width:130px}
img,video{max-width:100%;height:auto}article{padding:12px;background:white;margin:18px 0;border:1px solid #ccd5da}
a{color:#145a7a}h1{font-size:1.7rem}summary{cursor:pointer}small{display:block}
</style><h1>YOLO round1 — inspeção comparativa</h1>
<p>r1c01: controle; r1c02: bloco de aumento de dados; r1c03: duas classes.
Anotações à esquerda e detecções à direita. Classes originais: 0 verde, 1 vermelho, 2 azul.
Os modelos de classe única localizam indivíduos sem distinguir o subtipo.</p>
<p>Imagens com os limiares congelados. Os painéis finais são descritivos: todos os dados têm exposição histórica.
As galerias amostram os vídeos a cada 100 quadros e incluem o último; os MP4 contêm todos os quadros.</p>
<p id="decision"></p><p><a href="relatorio_round1.pdf">Relatório do round (PDF)</a></p>
<div id="filters"></div><p id="count" aria-live="polite"></p><div id="cards"></div>
<details><summary>Vídeos completos das condições e painéis filtrados</summary><div id="videos"></div></details>
<script>
const data=PAYLOAD;
const phases={selection_images:'Imagens de seleção',selection:'Vídeos de seleção',final:'Painel final'};
document.getElementById('decision').textContent='Escolha congelada na seleção: '+data.winner+'.';
const keys=['phase','condition','participant','frame'];
const names={phase:'Painel',condition:'Condição',participant:'Participante',frame:'Quadro'};
for(const key of keys){const label=document.createElement('label');label.textContent=names[key];const el=document.createElement('select');el.id=key;el.add(new Option('Todos',''));
let values=[...new Set(data.cards.map(x=>String(x[key])))];values.sort(key==='frame'||key==='participant'?(a,b)=>Number(a)-Number(b):undefined);
for(const v of values)el.add(new Option(key==='phase'?phases[v]:v,v));label.append(el);document.getElementById('filters').append(label);el.onchange=show;}
document.getElementById('phase').value='final';document.getElementById('frame').value='0';
function matches(x,video=false){return keys.every(k=>(video&&k==='frame')||!document.getElementById(k).value||String(x[k])===document.getElementById(k).value);}
function show(){const found=data.cards.filter(x=>matches(x));document.getElementById('count').textContent=found.length+' imagens correspondem aos filtros.';
const dest=document.getElementById('cards');dest.replaceChildren();
for(const x of found){const a=document.createElement('article'),p=document.createElement('p'),im=document.createElement('img');p.textContent=x.condition+' | '+phases[x.phase]+' | vídeo '+x.participant+' | quadro '+x.frame+' | confiança '+x.confidence;im.src=x.src;im.alt=p.textContent+'; anotações à esquerda e detecções à direita';im.loading='lazy';a.append(p,im);dest.append(a);}
const destv=document.getElementById('videos');destv.replaceChildren();
for(const x of data.videos.filter(x=>matches(x,true))){const a=document.createElement('article'),p=document.createElement('p'),v=document.createElement('video');p.textContent=x.condition+' | '+phases[x.phase]+' | vídeo '+x.participant+' | '+x.frames+' quadros';v.src=x.src;v.controls=true;v.preload='none';a.append(p,v);destv.append(a);}}
show();</script></html>'''.replace('PAYLOAD', payload)
    target = output / 'index.html'
    target.write_text(page, encoding='utf-8')
    print(target, len(cards), 'images', len(videos), 'videos')
    return target


if __name__ == '__main__':
    generate()
