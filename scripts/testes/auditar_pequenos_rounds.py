"""Read-only experimental checks, contact sheets, and final audit publication."""
import argparse,html
from pathlib import Path
from PIL import Image,ImageDraw
import cv2,numpy as np
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest
from scripts.pequenos.planos import validate_plan,TRAIN_GROUPS
from scripts.pequenos.registros import verify_inputs
from scripts.analise.avaliacao_temporal import evaluate_predictions


def contacts(batch):
    paths=sorted((batch/'relatorios').glob('pagina_*.png'))
    images=[Image.open(p).convert('RGB') for p in paths]
    w,h=images[0].size;canvas=Image.new('RGB',(w*3,(h+25)*((len(images)+2)//3)),(215,220,225));draw=ImageDraw.Draw(canvas)
    for i,(image,path) in enumerate(zip(images,paths)):
        x=(i%3)*w;y=(i//3)*(h+25);draw.text((x+5,y+5),path.stem,fill='black');canvas.paste(image,(x,y+25));image.close()
    out=batch/'relatorios/contato.png';canvas.save(out);return out


def audit_batch(key,batch):
    plan=read(batch/'plano.json');summary=read(batch/'resumo.json');execution=read(batch/'execucao.json')
    assert execution['status'] in ('computed_pending_visual_audit','complete')
    for path,h in plan['source_files'].items():assert file_digest(path)==h
    for path,h in plan['code'].items():assert file_digest(ROOT/path)==h
    expected={s['id'] for s in plan['samples']};count=0;results=[]
    base_index=read(ROOT/'resultados/ciclo_pequenos_20261019.json')
    base=Path(base_index['rounds'][key.split('/')[0]+'/round0'])
    truth={r['id']:r['annotations'] for r in read(base/'predicoes_k1.json')}
    assert set(truth)==expected
    for trial in summary['trials']:
        path=batch/f"predicoes_{trial['id']}.json";rows=read(path)
        assert len(rows)==133 and {r['id'] for r in rows}==expected
        assert all(r['annotations']==truth[r['id']] for r in rows)
        assert evaluate_predictions(rows,truth)==trial['summary']
        count+=len(rows);small=trial['summary']['aggregate']['cobertura_por_classe']['2']
        assert small['anotacoes']==93
        results.append(dict(id=trial['id'],f1=trial['summary']['aggregate']['por_grupo']['individuos']['f1'],small=small['localizadas'],small_gt=93,predictions_sha256=file_digest(path)))
    cards=read(batch/'imagens/manifesto.json');assert len(cards)==count
    for card in cards:
        image=cv2.imdecode(np.fromfile(batch/'imagens'/card['src'],np.uint8),cv2.IMREAD_COLOR)
        assert image is not None and image.shape==(516,1280,3)
    fits=0;models=0
    training=batch/'treinamento.json'
    if training.exists():
        data=read(training);fits=data['fits'];assert fits<=plan['fit_budget']
        verified_models={}
        for item in data['audit']:
            assert not set(item['train'])&set(item['held'])
            assert set(item['train'])|set(item['held'])<=TRAIN_GROUPS
            model_key=item['model_key']
            if model_key not in verified_models:
                model_path=Path(plan['model_directory'])/(model_key+'.joblib')
                metadata=read(model_path.with_suffix('.json'))
                assert file_digest(model_path)==metadata['sha256']
                assert set(metadata['identity']['groups'])==set(item['train'])
                assert metadata['identity']['options']['C']==item['C']
                weights=metadata['weight_audit']
                assert not weights['scaler_weighted'] and not weights['subtype_weighted']
                assert weights['weighted_small']==(metadata['counts']['2'] if weights['multiplier']==2 else 0)
                verified_models[model_key]=metadata
            assert set(verified_models[model_key]['identity']['groups'])==set(item['train'])
        for result in data['results'].values():
            if 'model_path' in result:
                assert file_digest(result['model_path'])==result['model_sha256'];models+=1
        for fold in data['folds']:
            assert fold['held'] in TRAIN_GROUPS
        if plan['round']==5:assert {f['held'] for f in data['folds']}==TRAIN_GROUPS
    elif plan['round']==5:
        folds=read(batch/'selecao_aninhada.json')
        assert len(folds)==9 and {f['held'] for f in folds}==TRAIN_GROUPS
        assert all(f['chosen'] in {c['id'] for c in plan['conditions']} for f in folds)
    verification=read(batch/'verificacao_pdf.json')
    assert file_digest(batch/'relatorio.pdf')==verification['pdf_sha256']
    assert file_digest(verification['generator_archive'])==verification['generator_sha256']
    if plan['variant']=='classico':
        revision=read(batch/'revisao_texto_classico.json')
        assert revision['status']=='complete' and revision['new_pdf_sha256']==verification['pdf_sha256']
        assert file_digest(batch/'documentacao_anterior/relatorio.pdf')==revision['old_pdf_sha256']
        assert revision['input_sha256']==verification['input_sha256']
    for path,h in verification['input_sha256'].items():assert file_digest(batch/path)==h
    assert len(list((batch/'relatorios').glob('pagina_*.png')))==verification['pages']
    return dict(track=key,batch=str(batch),images=count,pages=verification['pages'],fits=fits,models=models,results=results,invalid=summary.get('invalid',{}),metrics_verified=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--contacts',action='store_true');parser.add_argument('--final',action='store_true');parser.add_argument('--publish',action='store_true');parser.add_argument('--mark',nargs='+');args=parser.parse_args()
    index=read(ROOT/'resultados/ciclo_pequenos_20261019.json')
    if args.publish:
        publish_index(index);return
    if args.mark:
        path=ROOT/'analise/verificacao_visual_pequenos_ciclo.json';data=read(path) if path.exists() else {}
        for key in args.mark:
            batch=Path(index['rounds'][key]);data[key]=dict(batch=str(batch),pages={p.name:file_digest(p) for p in sorted((batch/'relatorios').glob('pagina_*.png'))},status='reviewed_all_pages',notes='All rendered pages inspected in contact sheet; legible charts/tables and no clipping, overlap or blank pages.')
        save(path,data);return
    batches=[(k,Path(v)) for k,v in index['rounds'].items() if not k.endswith('/round0')]
    if args.contacts:
        for key,batch in batches:
            out=batch/'relatorios/contato.png'
            if not out.exists():print(key,contacts(batch),flush=True)
        return
    if args.final:
        assert len(batches)==30
        for key,path in index['plans'].items():
            validate_plan(read(path))
            for request in Path(index['rounds'][key+'/round0']).glob('pedido_*.json'):
                verify_inputs(request)
        print('SOURCE AND FROZEN INPUT HASHES VERIFIED',flush=True)
    checks=[]
    for key,batch in batches:
        checks.append(audit_batch(key,batch));print('AUDIT',key,flush=True)
        save(ROOT/'analise/auditoria_pequenos_round1_5_20261019.json',dict(status='in_progress',checks=checks))
    save(ROOT/'analise/auditoria_pequenos_round1_5_20261019.json',dict(status='structural_complete_visual_pending',checks=checks,images=sum(c['images'] for c in checks),pages=sum(c['pages'] for c in checks),fits=sum(c['fits'] for c in checks)))
    if args.final:
        visual=read(ROOT/'analise/verificacao_visual_pequenos_ciclo.json')
        for key,batch in batches:
            check=visual[key]
            assert check['status']=='reviewed_all_pages' and check['batch']==str(batch)
            assert check['pages']=={p.name:file_digest(p) for p in sorted((batch/'relatorios').glob('pagina_*.png'))}
        for key,batch in batches:
            execution=read(batch/'execucao.json');execution.update(status='complete',structural_audit='analise/auditoria_pequenos_round1_5_20261019.json',visual_audit='analise/verificacao_visual_pequenos_ciclo.json');save(batch/'execucao.json',execution)
            verification=read(batch/'verificacao_pdf.json');verification.update(visual_review='reviewed_all_pages',visual_evidence='analise/verificacao_visual_pequenos_ciclo.json');save(batch/'verificacao_pdf.json',verification)
            revision=batch/'revisao_texto_classico.json'
            if revision.exists():
                record=read(revision);record['visual_review']='reviewed_all_pages';save(revision,record)
        audit=read(ROOT/'analise/auditoria_pequenos_round1_5_20261019.json');audit.update(status='complete',source_and_frozen_input_hashes_verified=True);save(ROOT/'analise/auditoria_pequenos_round1_5_20261019.json',audit)
        index.update(status='round5_complete_audited',next_round=None,next_stage='selection_not_started',
                     audit_round1_5=str(ROOT/'analise/auditoria_pequenos_round1_5_20261019.json'))
        save(ROOT/'resultados/ciclo_pequenos_20261019.json',index)
    publish_index(index)


def publish_index(index):
    page=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Ciclo pequenos</title><style>body{font:17px system-ui;max-width:1200px;margin:30px auto;color:#163947}td,th{padding:10px;border-bottom:1px solid #ccd}a{color:#006878}</style><h1>Ciclo pequenos — rounds0 a5</h1>',
          '<p>Famílias independentes. F1 de localização0+2, IoU ≥0,50. Desenvolvimento historicamente exposto; round5 é avaliação aninhada exploratória. Não é painel final.</p>',
          '<p><a href="../analise/analise_pequenos_round1_5_20261019.md">Análise consolidada dos rounds1–5</a>. Nos híbridos, rounds0–2 usam filtros completos congelados; rounds3–4 mostram seleção OOF aparente; round5 usa avaliação aninhada exploratória. Compare controle e candidata dentro do mesmo round, sem tratar esses regimes como equivalentes.</p>',
          '<table><tr><th>Linha / round</th><th>Condição</th><th>F1 0+2</th><th>Pequenos</th><th>Resultados</th></tr>']
    completed=sum(not key.endswith('/round0') for key in index['rounds'])
    status='Auditoria estrutural e visual concluída.' if index['status']=='round5_complete_audited' else 'Auditoria final ainda não concluída.'
    page.insert(1,f"<p><strong>{completed}/30 lotes dos rounds1–5 calculados.</strong> {status}</p>")
    for key,path in index['rounds'].items():
        batch=Path(path);summary=read(batch/'resumo.json');relative=batch.relative_to(ROOT/'resultados').as_posix()
        for trial in summary['trials']:
            aggregate=trial['summary']['aggregate'];small=aggregate['cobertura_por_classe']['2'];f1=aggregate['por_grupo']['individuos']['f1']
            page.append(f"<tr><td>{html.escape(key)}</td><td>{html.escape(trial['id'])}</td><td>{f1:.4f}</td><td>{small['localizadas']}/{small['anotacoes']}</td><td><a href='{relative}/relatorio.pdf'>PDF</a> · <a href='{relative}/imagens/index.html'>Imagens</a></td></tr>")
    page.append('</table><p>Vídeos e seleção externa deste ciclo ainda não executados.</p></html>')
    (ROOT/'resultados/ciclo_pequenos_20261019.html').write_text('\n'.join(page),encoding='utf-8')

if __name__=='__main__':main()
