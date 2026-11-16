"""Render saved predictions with the classical side-by-side image renderer."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import cv2
import numpy as np
from scripts.limiarizacao.inspecionar_imagem import desenhar_painel
from scripts.limiarizacao.hibrido import read_manifest
from scripts.hibridos.executar_rodada import MANIFEST
from scripts.hibridos.ciclo_blobs_escalas import sample_data


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_hash(source, sources, root):
    normalized={(root/Path(path)).resolve():value for path,value in sources.items()}
    return normalized.get(Path(source).resolve())


def comparison(image,row,title):
    def records(boxes,labels):
        if len(boxes)!=len(labels):raise ValueError('box/label count mismatch')
        output=[]
        for box,label in zip(boxes,labels):
            if len(box)!=4 or not np.isfinite(box).all() or label not in (0,1,2):raise ValueError('invalid geometry or label')
            output.append(dict(zip(('caixa_x_px','caixa_y_px','caixa_largura_px','caixa_altura_px'),box),classe=int(label)))
        return output
    annotations=np.asarray(row['annotations']).reshape(-1,5)
    color=cv2.cvtColor(image,cv2.COLOR_GRAY2BGR) if image.ndim==2 else image
    left=desenhar_painel(cv2,np,color,records(annotations[:,1:],annotations[:,0]),f'Anotacoes: {len(annotations)}')
    right=desenhar_painel(cv2,np,color,records(row['boxes'],row['labels']),f"Deteccoes: {len(row['boxes'])} | {title}")
    return np.concatenate([left,right],axis=1)


def lookup_from_plan(plan):
    if 'samples' not in plan:
        _, samples = read_manifest(MANIFEST)
    else:
        samples = [dict(sample, image=Path(sample['image']), annotation=Path(sample['annotation'])) for sample in plan['samples']]
    lookup = {(sample['video_id'], sample['frame']): sample for sample in samples}
    if len(lookup) != len(samples):
        raise ValueError('duplicate frozen samples')
    return lookup


def generate(directory, lookup=None):
    directory=Path(directory).resolve();plan=json.loads((directory/'plano.json').read_text(encoding='utf-8'))
    output=directory/'imagens';output.mkdir(exist_ok=True)
    if lookup is None:
        lookup=lookup_from_plan(plan)
    summary=json.loads((directory/'resumo.json').read_text(encoding='utf-8'));trials=summary.get('trials',[])
    leaders={t['id'] for t in sorted(trials,key=lambda t:-(t['summary']['aggregate']['principal']['por_classe']['0']['f1'] or 0))[:3]}
    if trials:leaders.add(trials[0]['id'])
    images={};cards=[];inputs={};sources={}
    for path in sorted(directory.glob('predicoes_*.json')):
        rows=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(rows,list):continue
        name=path.stem.removeprefix('predicoes_');kind='aninhada' if name=='aninhadas' else 'oof' if name.startswith('oof_') or name=='oof' else 'externo'
        identifier=name.removeprefix('oof_')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',identifier):raise ValueError('invalid configuration ID')
        inputs[path.name]=digest(path)
        seen=set()
        for row in rows:
            if kind=='oof' and trials and identifier not in leaders and row['video_id'] in seen:continue
            seen.add(row['video_id'])
            key=(row['video_id'],row['frame']);sample=lookup[key]
            if sample['split']!=('train' if kind in ('oof','aninhada') else 'validation'):raise ValueError('prediction split mismatch')
            if not re.fullmatch(r'[A-Za-z0-9_-]+',str(key[0])):raise ValueError('invalid video ID')
            if key not in images:
                for field in ('image','annotation'):
                    src=sample[field];expected=source_hash(src,plan['sources'],Path(__file__).resolve().parents[2])
                    if expected is None or digest(src)!=expected:raise ValueError('original source changed: '+str(src))
                    sources[str(src)]=expected
                images[key]=sample_data(sample)
            image,annotations=images[key];np.testing.assert_array_equal(np.asarray(row['annotations']).reshape(-1,5),annotations)
            picture=comparison(image,row,identifier)
            target=output/kind/identifier/f'{key[0]}_frame_{key[1]}'/'comparacao.png';target.parent.mkdir(parents=True,exist_ok=True)
            ok,png=cv2.imencode('.png',picture)
            if not ok:raise ValueError('PNG encoding failed')
            raw=png.tobytes()
            if target.exists():
                if target.read_bytes()!=raw:raise ValueError('refusing to overwrite different image')
            else:target.write_bytes(raw)
            decoded=cv2.imdecode(np.frombuffer(target.read_bytes(),np.uint8),cv2.IMREAD_COLOR)
            np.testing.assert_array_equal(decoded,picture)
            m=row['evaluation']['principal']['por_classe']['0']
            cards.append({'kind':kind,'config':identifier,'video':str(key[0]),'frame':key[1],'src':target.relative_to(output).as_posix(),'f1':m['f1'],'tp':m['tp'],'fp':m['fp'],'fn':m['fn'],'sha256':hashlib.sha256(raw).hexdigest()})
        print(f'IMAGES {directory.parent.name} {name}: {len(rows)}',flush=True)
    payload=json.dumps(cards,ensure_ascii=False).replace('<','\\u003c')
    page='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Comparações por quadro</title>
<style>body{font:17px system-ui;margin:24px;background:#f3f5f6;color:#163449}header{position:sticky;top:0;background:#f3f5f6;padding:12px}select,button{font:inherit;padding:7px;margin:4px}img{max-width:100%;background:#222}p{max-width:1000px}a{color:#09678c}</style>
<h1>TITLE — imagens comparativas</h1><p>Anotações à esquerda; detecções à direita. As cores indicam classes, como nos métodos clássicos, e não acerto/erro. OOF: participante fora do treino; controle e três líderes mostram todos os quadros, demais condições mostram o primeiro quadro de cada participante; aninhadas: escolha interna também exclui esse participante. Externo: painel historicamente observado. Clique na imagem para abrir em resolução original.</p>
<header><label>Painel <select id="kind"></select></label><label>Configuração <select id="config"></select></label><label>Vídeo <select id="video"></select></label><label>Quadro <select id="frame"></select></label><button id="prev">Anterior</button><button id="next">Próximo</button></header><p id="info"></p><a id="link" target="_blank"><img id="picture" alt="Anotações e detecções lado a lado"></a><script>
const data=PAYLOAD,keys=['kind','config','video','frame'];
function fill(level){let rows=data;for(let i=0;i<level;i++)rows=rows.filter(r=>String(r[keys[i]])===document.getElementById(keys[i]).value);for(let i=level;i<keys.length;i++){const s=document.getElementById(keys[i]),old=s.value;s.replaceChildren();for(const v of [...new Set(rows.map(r=>String(r[keys[i]])))]){const o=document.createElement('option');o.value=v;o.textContent=v;s.append(o)}if([...s.options].some(o=>o.value===old))s.value=old;rows=rows.filter(r=>String(r[keys[i]])===s.value)}show()}
function show(){const r=data.find(r=>keys.every(k=>String(r[k])===document.getElementById(k).value));if(!r)return;document.getElementById('picture').src=r.src;document.getElementById('link').href=r.src;document.getElementById('info').textContent=`${r.config} | vídeo ${r.video}, quadro ${r.frame} | classe 0: TP ${r.tp}, FP ${r.fp}, FN ${r.fn}, F1 ${r.f1===null?'indefinido':r.f1.toFixed(4)} | ${data.length} imagens nesta galeria`;}
keys.forEach((k,i)=>document.getElementById(k).onchange=()=>fill(i+1));for(const [id,delta] of [['prev',-1],['next',1]])document.getElementById(id).onclick=()=>{const s=document.getElementById('frame');s.selectedIndex=Math.max(0,Math.min(s.options.length-1,s.selectedIndex+delta));show()};fill(0);
</script></html>'''.replace('TITLE',html.escape(directory.parent.name)).replace('PAYLOAD',payload)
    (output/'index.html').write_text(page,encoding='utf-8')
    manifest={'count':len(cards),'inputs':inputs,'sources':sources,'renderer_sha256':digest(__file__),'classical_renderer_sha256':digest(Path(__file__).parents[1]/'limiarizacao/inspecionar_imagem.py'),'images':cards,'verified_decode_exact':True,'training_executed':False}
    (output/'manifesto.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    for name,h in inputs.items():assert digest(directory/name)==h
    return output/'index.html'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('batch',type=Path);args=parser.parse_args();print(generate(args.batch))
