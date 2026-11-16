"""Verify completed small-object panels and publish their local media index."""
import argparse,html
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
from scripts.pequenos.paineis.painel import INDEX,validate_replay,verify_files,freeze
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest,probe_video
from scripts.temporais.executar import annotations
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.testes.auditar_pequenos_rounds import contacts

VISUAL=ROOT/'analise/verificacao_visual_paineis_pequenos_20261020.json'


def media_contact(batch):
    media=read(batch/'midias.json')
    if not media:return None
    canvas=Image.new('RGB',(1260,190*((len(media)+2)//3)),(220,227,230));draw=ImageDraw.Draw(canvas)
    for i,item in enumerate(media):
        capture=cv2.VideoCapture(item['path']);capture.set(cv2.CAP_PROP_POS_FRAMES,item['frames']//2);ok,frame=capture.read();capture.release()
        if not ok:raise ValueError('video sample unreadable')
        image=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));image.thumbnail((420,169))
        x=(i%3)*420;y=(i//3)*190;canvas.paste(image,(x,y+20));draw.text((x+4,y+3),Path(item['path']).stem,fill='black')
    path=batch/'contato_videos.png';canvas.save(path);return path


def audit(key,batch):
    plan=read(batch/'plano.json');summary=read(batch/'resumo.json')
    verify_files(plan['sources']);verify_files({ROOT/p:h for p,h in plan['code'].items()})
    origin=plan['anchor_replay'];verify_files({origin['path']:origin['sha256'],origin['plan']:origin['plan_sha256']})
    if plan['new_fits']!=0:raise ValueError('unexpected fits')
    for spec in plan.get('models',{}).values():
        if file_digest(spec['model_file'])!=spec['model_sha256']:raise ValueError('model changed')
    if plan['variant']=='hibrido':
        spec=plan['base']['models'][plan['base']['frozen_winner']]
        if file_digest(spec['model_file'])!=spec['model_sha256']:raise ValueError('anchor model changed')
    truth={}
    for item in plan['items']:
        if file_digest(item['video_path'])!=item['video_sha256']:raise ValueError('video changed')
        if plan['phase']=='selection_images':
            if file_digest(item['annotation_path'])!=item['annotation_sha256']:raise ValueError('annotation changed')
            truth[item['id']]=annotations(item)
        else:
            for ann in item['annotations']:
                if file_digest(ann['path'])!=ann['sha256']:raise ValueError('annotation changed')
                truth[f'{item["participant"]}:{ann["frame_index"]}']=annotations(dict(item,annotation_path=ann['path']))
    anchor={r['id']:r for r in read(origin['path'])};images=0;pred_hashes={}
    aliases={}
    if plan.get('identical_condition_replay'):
        from scripts.pequenos.paineis.reuso.identidade import certify
        proof=certify(plan,origin)
        if proof!=plan['identical_condition_replay']:raise ValueError('duplicate-condition proof changed')
        aliases=proof['aliases']
    expected_cards=set()
    for trial in summary['trials']:
        path=batch/f'predicoes_{trial["id"]}.json';rows=read(path);validate_replay(rows,truth)
        expected_cards.update((trial['id'],str(r['participant']),r['frame_index']) for r in rows if r['visual_sample'])
        if evaluate_predictions(rows,truth)!=trial['summary']:raise ValueError('metrics disagree')
        if trial['id']=='frozen' or trial['id'] in aliases:
            for r in rows:
                if any(r[k]!=anchor[r['id']][k] for k in ('boxes','labels','scores','label_semantics')):raise ValueError('anchor replay changed')
        pred_hashes[path.name]=file_digest(path)
    cards=read(batch/'imagens/manifesto.json')
    if len(cards)!=len(expected_cards) or {(r['config'],str(r['participant']),r['frame']) for r in cards}!=expected_cards:raise ValueError('gallery sample set differs')
    for card in cards:
        image=cv2.imdecode(np.fromfile(batch/'imagens'/card['src'],np.uint8),cv2.IMREAD_COLOR)
        if image is None or image.shape!=(516,1280,3):raise ValueError('gallery corrupt')
        images+=1
    media=read(batch/'midias.json')
    if plan['phase']!='selection_images' and len(media)!=4*len(plan['conditions']):raise ValueError('missing videos')
    if media:
        expected_media={f'{c["id"]}__video_{v["participant"]}.mp4' for c in plan['conditions'] for v in plan['items']}
        if {Path(m['path']).name for m in media}!=expected_media:raise ValueError('video identities differ')
    for item in media:
        path=Path(item['path'])
        if read(path.with_suffix('.json'))!=item or file_digest(path)!=item['sha256']:raise ValueError('media hash mismatch')
        meta=probe_video(path)
        if meta['frame_count']!=item['frames'] or not np.isclose(meta['fps'],item['fps']):raise ValueError('video metadata mismatch')
        capture=cv2.VideoCapture(str(path))
        for frame in (0,item['frames']//2,item['frames']-1):
            capture.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,pixels=capture.read()
            if not ok or pixels.shape!=(516,1280,3):raise ValueError('video endpoint unreadable')
        capture.release()
    pdf=read(batch/'verificacao_pdf.json')
    if file_digest(batch/'relatorio.pdf')!=pdf['pdf_sha256'] or file_digest(pdf['generator_archive'])!=pdf['generator_sha256']:raise ValueError('PDF changed')
    verify_files({batch/n:h for n,h in pdf['input_sha256'].items()})
    return dict(key=key,batch=str(batch),samples=len(truth),conditions=len(summary['trials']),images=images,
                videos=len(media),encoded_frames=sum(m['frames'] for m in media),pages=pdf['pages'],
                predictions=pred_hashes,pdf_sha256=pdf['pdf_sha256'])


def publish(index):
    states={'complete_audited':'Concluído e auditado',
            'selection_complete_audited_final_pending':'Seleção auditada; vídeos finais pendentes',
            'selection_computed_controller_transition_pending':'Seleção calculada; transição de execução pendente',
            'selection_running':'Vídeos de seleção em execução','final_running':'Vídeos finais em execução',
            'computed_pending_audit':'Calculado; auditoria pendente',
            'selection_images_running':'Seleção em imagens — fechamento em andamento'}
    labels={'limiarizacao_classico':'Limiarização clássica','limiarizacao_hibrido':'Limiarização híbrida',
            'blobs_classico':'Blobs clássico','blobs_hibrido':'Blobs híbrido',
            'watershed_classico':'Watershed clássico','watershed_hibrido':'Watershed híbrido'}
    phases={'selection_images':'Imagens de seleção','selection':'Vídeos de seleção','final':'Vídeos finais'}
    rows=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Seleção e vídeos — pequenos</title><style>body{font:17px system-ui;margin:30px auto;max-width:1200px;color:#163947}td,th{padding:12px;border-bottom:1px solid #ccd}a{color:#006878}</style><h1>Seleção e vídeos — ciclo de pequenos</h1>',
          '<p>Famílias independentes; F1 de localização das classes 0 e 2 agrupadas, IoU ≥ 0,50. Referência anterior preservada. Dados historicamente expostos. MP4 com anotações à esquerda e detecções à direita.</p>',
          '<p>Painéis calculados: '+str(len(index['panels']))+'/18. '+html.escape(states.get(index['status'],index['status']))+'.</p>',
          '<p><a href="ciclo_pequenos_20261019.html">Rounds 0–5</a></p>']
    if index.get('freezes'):
        rows.append('<h2>Decisão congelada antes dos vídeos finais</h2><ul>')
        for key,locked in index['freezes'].items():
            label=labels[key]
            rows.append(f'<li><b>{label}</b>: {locked["winner"]} — '+('candidata promovida' if locked['promoted'] else 'referência anterior mantida')+'.')
            if key+'/final' in index['panels']:
                batch=Path(index['panels'][key+'/final']);relative=batch.relative_to(ROOT/'resultados').as_posix()
                for media in read(batch/'midias.json'):
                    name=Path(media['path']).name
                    if name.startswith(locked['winner']+'__'):
                        rows.append(f' <a href="{relative}/{name}">Vídeo {name.split("_")[-1][:-4]}</a>')
            rows.append('</li>')
        rows.append('</ul>')
    rows.append('<h2>Todos os controles e candidatas</h2><table><tr><th>Trilha / etapa</th><th>Condição</th><th>F1</th><th>Pequenos</th><th>Visualizar</th></tr>')
    for key,directory in index['panels'].items():
        batch=Path(directory);relative=batch.relative_to(ROOT/'resultados').as_posix();summary=read(batch/'resumo.json')
        track,phase=key.split('/')
        for trial in summary['trials']:
            metric=trial['summary']['aggregate']['por_grupo']['individuos'];small=trial['summary']['aggregate']['cobertura_por_classe']['2']
            rows.append(f'<tr><td>{labels[track]}<br>{phases[phase]}</td><td>{trial["id"]}</td><td>{metric["f1"]:.4f}</td><td>{small["localizadas"]}/{small["anotacoes"]}</td><td><a href="{relative}/index.html">Vídeos / lote</a> · <a href="{relative}/imagens/index.html">Imagens</a> · <a href="{relative}/relatorio.pdf">PDF</a></td></tr>')
    rows.append('</table><p>frozen = referência anterior; k1 = controle espacial reajustado nos híbridos. Vídeos finais não escolhem parâmetros.</p></html>')
    (ROOT/'resultados/paineis_pequenos_20261020.html').write_text('\n'.join(rows),encoding='utf-8')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--contacts',action='store_true');parser.add_argument('--mark',nargs='+');parser.add_argument('--final',action='store_true');parser.add_argument('--publish',action='store_true');args=parser.parse_args()
    index=read(INDEX)
    if args.publish:publish(index);return
    if args.mark:
        visual=read(VISUAL) if VISUAL.exists() else {}
        for key in args.mark:
            batch=Path(index['panels'][key]);files=list((batch/'relatorios').glob('pagina_*.png'))
            if (batch/'contato_videos.png').exists():files.append(batch/'contato_videos.png')
            visual[key]={str(p.relative_to(batch)):file_digest(p) for p in files}
        save(VISUAL,visual);return
    if args.contacts:
        for key,directory in index['panels'].items():
            batch=Path(directory)
            if not (batch/'relatorios/contato.png').exists():print(key,contacts(batch),flush=True)
            if read(batch/'midias.json') and not (batch/'contato_videos.png').exists():print(key,media_contact(batch),flush=True)
        return
    checks=[]
    if args.final and len(index['panels'])!=18:raise ValueError('18 panels required')
    if args.final:
        for key in index['plans']:
            selection=Path(index['panels'][key+'/selection'])
            final=read(Path(index['panels'][key+'/final'])/'plano.json')
            locked=read(selection/'congelamento.json')
            decision=freeze(read(selection/'resumo.json')['trials'],'selection')
            if any(locked[k]!=v for k,v in decision.items()):raise ValueError('freeze decision changed')
            if locked!=index['freezes'][key] or locked!=final['freeze']:raise ValueError('freeze mismatch')
            if locked['selection_summary_sha256']!=file_digest(selection/'resumo.json'):raise ValueError('selection changed after freeze')
            if any(final[k]!=locked[k] for k in ('conditions','models','reference')):raise ValueError('final changed frozen conditions')
        for directory in index['panels'].values():
            batch=Path(directory);revision=read(batch/'revisao_documental.json')
            verify_files({batch/name:digest for name,digest in revision['unchanged_inputs'].items()})
            if file_digest(batch/'relatorio.pdf')!=revision['new_pdf_sha256']:raise ValueError('documentary revision mismatch')
            if file_digest(batch/'documentacao_anterior/relatorio.pdf')!=revision['old_pdf_sha256']:raise ValueError('historical PDF changed')
    for key,directory in index['panels'].items():
        checks.append(audit(key,Path(directory)));print('AUDIT',key,flush=True)
        save(ROOT/'analise/auditoria_paineis_pequenos_20261020.json',dict(status='in_progress',checks=checks))
    if args.final:
        visual=read(VISUAL)
        for key,directory in index['panels'].items():
            batch=Path(directory);files=list((batch/'relatorios').glob('pagina_*.png'))
            if read(batch/'midias.json'):files.append(batch/'contato_videos.png')
            if visual.get(key)!={str(p.relative_to(batch)):file_digest(p) for p in files}:raise ValueError('visual review pending '+key)
            execution=read(batch/'execucao.json');execution['status']='complete_audited';save(batch/'execucao.json',execution)
            pdf=read(batch/'verificacao_pdf.json');pdf['visual_review']='reviewed_all_pages';save(batch/'verificacao_pdf.json',pdf)
        index['status']='complete_audited';save(INDEX,index)
    save(ROOT/'analise/auditoria_paineis_pequenos_20261020.json',dict(status='complete' if args.final else 'structural_checked',checks=checks,
         images=sum(c['images'] for c in checks),videos=sum(c['videos'] for c in checks),pages=sum(c['pages'] for c in checks),encoded_frames=sum(c['encoded_frames'] for c in checks)))
    publish(index)


if __name__=='__main__':main()
