"""Authorized recovery round0: nested LOGO, saved models, review and report."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import cv2
import joblib
import numpy as np
import sklearn
import skimage
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.features import assign, describe
from algoritmos.hibridos.proposals import suppress
from algoritmos.hibridos.treinamento import evaluated_row, summarize
from scripts.hibridos import treino_blobs_recuperacao as training
from scripts.hibridos.selecao_blobs_recuperacao import nested, metric_row
from scripts.hibridos.ciclo_blobs_escalas import ROOT, INDEX, read, save, digest, stamp, preflight, sample_data, classic_result, OLD_INITIAL
from scripts.hibridos.versoes import archive_sources

BASE=ROOT/'resultados/frame-to-frame/blobs_hibrido'
CURRENT=BASE/'ciclo_recuperacao_aninhada.json'
PREPARED=ROOT/'analise/plano_executavel_blobs_recuperacao_revisao2.json'


def conditions():
    plan=read(PREPARED)
    for name,expected in plan['code'].items():
        if digest(ROOT/name)!=expected:raise ValueError('prepared source changed: '+name)
    result=deepcopy(plan['conditions'])
    if len(result)!=4 or any(c['mining']['rounds'] for c in result):raise ValueError('unexpected grid')
    for n,c in enumerate(result,1):c['prepared_id']=c['id'];c['id']=f'r0c{n:02d}'
    return result


def verify_rows(rows,summary):
    reconstructed=[]
    for row in rows:
        record={**row,'annotations':np.asarray(row['annotations']).reshape(-1,5)}
        reconstructed.append(evaluated_row(record,np.asarray(row['boxes']).reshape(-1,4),row['labels']))
    if summarize(reconstructed)!=summary:raise ValueError('serialized evaluations differ')


def review_sheet(directory,records,model,samples):
    output=directory/'revisao_negativos';output.mkdir()
    seen=set();cards=[]
    for record,sample in zip(records,samples):
        if record['group'] in seen:continue
        seen.add(record['group'])
        pool=np.flatnonzero((assign(record['boxes'],record['annotations'])==3)&(record['labels']==-1))
        if not len(pool):continue
        margins=model['acceptance'].decision_function(record['features'][pool,:model['dimensions']])
        selected=suppress(record['boxes'][pool],margins,.1)[:2]
        image,annotations=sample_data(sample)
        for j in selected:
            box=record['boxes'][pool[j]];x,y,w,h=box;cx,cy=x+w/2,y+h/2
            left=max(0,int(cx-120));top=max(0,int(cy-90));right=min(image.shape[1],left+240);bottom=min(image.shape[0],top+180)
            picture=image[top:bottom,left:right].copy()
            cv2.rectangle(picture,(int(x)-left,int(y)-top),(int(x+w)-left,int(y+h)-top),(0,140,255),1)
            picture=cv2.resize(picture,(720,540),interpolation=cv2.INTER_NEAREST)
            identifier=f'n{len(cards)+1:03d}'
            cv2.imwrite(str(output/f'{identifier}.png'),picture)
            cards.append({'id':identifier,'participant':record['group'],'frame':record['frame'],
                'image':f'{identifier}.png','box':box.tolist(),'margin':float(margins[j]),'decision':'pending',
                'source_image':str(sample['image']),
                'image_sha256':record['image_sha256'],
                'annotation_sha256':training.array_hash(annotations,np.float64)})
    payload={'status':'pending_human_review','reviewer':'','records':cards,'rule':'Only explicitly confirmed negatives may be mined in a future training stage.'}
    save(output/'pendentes.json',payload)
    data=json.dumps(payload,ensure_ascii=False).replace('<','\\u003c')
    html='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Revisão de candidatos a negativos</title>
    <style>body{font:17px/1.5 system-ui;background:#f3f5f6;max-width:1100px;margin:30px auto;padding:20px;color:#163449}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}article{background:white;padding:16px;border-radius:10px}img{width:100%}select,input,button{font:inherit;padding:8px}header{position:sticky;top:0;background:#f3f5f6;padding:10px;border-bottom:1px solid #ccc}</style>
    <h1>Revisão de candidatos a negativos difíceis</h1><p>A caixa laranja indica a proposta. O entorno ajuda a distinguir indivíduo, artefato e fundo. Ausência de anotação não prova que seja negativo. Se houver dúvida, marque incerto. Nenhuma escolha altera as anotações ou o treino já executado.</p>
    <header><label>Revisor: <input id="reviewer" placeholder="Seu nome"></label> <button id="export">Baixar decisões JSON</button> <span id="status"></span></header><div class="grid" id="grid"></div><script>
    const data=PAYLOAD;
    for(const r of data.records){const a=document.createElement('article');const title=document.createElement('h2');title.textContent=r.id+' | participante '+r.participant+' | quadro '+r.frame;a.append(title);const img=document.createElement('img');img.src=r.image;a.append(img);const p=document.createElement('p');p.textContent='Margem do SVM de controle: '+r.margin.toFixed(3)+' (não é probabilidade).';a.append(p);const s=document.createElement('select');for(const [v,t] of [['pending','Ainda não revisado'],['negative','Negativo confirmado'],['possible_individual','Possível indivíduo'],['uncertain','Incerto']]){const o=document.createElement('option');o.value=v;o.textContent=t;s.append(o)}s.onchange=()=>{r.decision=s.value;document.getElementById('status').textContent=data.records.filter(x=>x.decision!=='pending').length+'/'+data.records.length+' revisados'};a.append(s);document.getElementById('grid').append(a)}
    document.getElementById('export').onclick=()=>{const name=document.getElementById('reviewer').value.trim();if(!name){alert('Informe o revisor.');return}data.reviewer=name;data.status='human_review_export';const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='revisao_negativos_blobs.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
    </script></html>'''.replace('PAYLOAD',data)
    (output/'index.html').write_text(html,encoding='utf-8')
    return len(cards)


def run():
    if CURRENT.exists():raise FileExistsError('Cycle already registered; inspect its state before any retry.')
    items=conditions();train,panel,sources=preflight();cv2.setNumThreads(1)
    name=stamp();directory=BASE/'round0'/name;directory.mkdir(parents=True)
    code={p.relative_to(ROOT).as_posix():digest(p) for folder in ('algoritmos','scripts') for p in (ROOT/folder).rglob('*.py') if not any(x in p.parts for x in ('historico','__pycache__'))}
    plan={'cycle':'recuperacao_aninhada','round':'round0','conditions':items,'sources':sources,'code':code,
          'prepared':str(PREPARED.relative_to(ROOT)),'prepared_sha256':digest(PREPARED),
          'design':'analise/plano_round0_blobs_recuperacao.md','design_sha256':digest(ROOT/'analise/plano_round0_blobs_recuperacao.md'),
          'budget':{'nested_fits':180,'complete_fits':4,'train_frames':133,'external_frames':45},
          'archives':archive_sources(code,'blobs','recuperacao_aninhada',name)}
    save(directory/'plano.json',plan);save(CURRENT,{'cycle':plan['cycle'],'batch':str(directory.relative_to(ROOT))})
    state={'status':'extracting','fits':0};save(directory/'execucao.json',state)
    records={}
    for item in items:
        rows=[]
        for i,sample in enumerate(train):
            image,annotations=sample_data(sample)
            rows.append(training.prepare(image,annotations,sample,item['config']))
            if i%30==0:print(f"EXTRACT {item['id']} {i}/133",flush=True)
        records[item['id']]=rows;joblib.dump(rows,directory/f"cache_{item['id']}.joblib",compress=3)
    original_fit=training.fit
    def monitored(*args,**kwargs):
        model,trace=original_fit(*args,**kwargs);state['fits']+=1+trace['rounds']
        state['status']='training';save(directory/'execucao.json',state)
        print(f"FIT {state['fits']}/184 groups={model['groups']} counts={model['counts']}",flush=True)
        return model,trace
    with patch.object(training,'fit',monitored):
        outcome=nested(records,items,'r0c01',180)
        save(directory/'selecao_interna.json',outcome)
        save(directory/'predicoes_aninhadas.json',outcome['outer_predictions'])
        verify_rows(read(directory/'predicoes_aninhadas.json'),outcome['outer'])
        summaries=[];models={}
        for item in items:
            model,trace=training.fit(records[item['id']],item['options'],item['config'],item['threshold'],item['mining'])
            models[item['id']]=model
            model_dir=ROOT/'algoritmos/hibridos/modelos/blobs/round0'/name/item['id'];model_dir.mkdir(parents=True)
            joblib.dump(model,model_dir/'model.joblib');save(model_dir/'model.json',{'sha256':digest(model_dir/'model.joblib'),
                'config':model['config'],'groups':model['groups'],'code':code,'versions':{'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__},'inference_module':'algoritmos.hibridos.blobs_recuperacao'})
            loaded=algorithm.load_model(model_dir);rows=[]
            for sample in panel:
                image,annotations=sample_data(sample);b,l,s=algorithm.predict(image,loaded)
                expected=algorithm.predict(image,model)
                for a,z in zip((b,l,s),expected):np.testing.assert_array_equal(a,z)
                rows.append(evaluated_row({**sample,'annotations':annotations},b,l))
            save(directory/f"predicoes_{item['id']}.json",rows);summary=summarize(rows);verify_rows(read(directory/f"predicoes_{item['id']}.json"),summary)
            summaries.append({'id':item['id'],**summary,'counts':model['counts'],'model':str(model_dir.relative_to(ROOT))})
    previous=ROOT/read(INDEX)['completed']['5']
    if read(directory/'predicoes_r0c01.json')!=read(previous/'predicoes_SVM.json'):raise ValueError('control failed exact external reproduction')
    old=read(previous/'resumo.json')['selected']['oof']
    if outcome['final_trials'][0]['summary']!=old:raise ValueError('control OOF differs from old round5')
    classics=[]
    for item in read(OLD_INITIAL/'plano.json')['controls']:
        rows=[]
        for sample in panel:
            image,annotations=sample_data(sample);native=classic_result(image,{'family':'blobs','classic':item},'blobs')
            boxes=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in native.deteccoes],float).reshape(-1,4)
            rows.append(evaluated_row({**sample,'annotations':annotations},boxes,[d.classe for d in native.deteccoes]))
        summary=summarize(rows);save(directory/f"predicoes_{item['id']}.json",rows);verify_rows(read(directory/f"predicoes_{item['id']}.json"),summary)
        classics.append({'id':item['id'],**summary})
    review_count=review_sheet(directory,records['r0c03'],models['r0c01'],train)
    summary={'round':'round0','cycle':plan['cycle'],'decision':outcome['final_decision'],
             'internal':outcome['final_trials'],'nested':outcome['outer'],'external':summaries,'classics':classics,
             'fits':state['fits'],'review_count':review_count,'promoted':False}
    save(directory/'resumo.json',summary)
    for name,h in sources.items():assert digest(name)==h,name
    for name,h in code.items():assert digest(ROOT/name)==h,name
    save(directory/'verificacao.json',{'control_external_exact':True,'control_oof_exact':True,'source_hashes_unchanged':True,'nested_serialized_frames':133,'external_serialized_frames':405,'loaded_equivalence_frames':180})
    state['status']='metrics_verified_report_pending';save(directory/'execucao.json',state)
    from scripts.analise.relatorio_round0_blobs_recuperacao import report
    report(directory);state['status']='completed';save(directory/'execucao.json',state)
    from scripts.analise.imagens_round_hibrido import generate
    state['status']='images_pending';save(directory/'execucao.json',state)
    generate(directory);state['status']='completed';save(directory/'execucao.json',state)
    print('COMPLETE '+str(directory),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--executar',action='store_true');parser.add_argument('--somente-relatorio',type=Path);args=parser.parse_args()
    if args.somente_relatorio:
        from scripts.analise.relatorio_round0_blobs_recuperacao import report
        report(args.somente_relatorio)
    elif args.executar:run()
    else:parser.error('choose --executar or --somente-relatorio')
