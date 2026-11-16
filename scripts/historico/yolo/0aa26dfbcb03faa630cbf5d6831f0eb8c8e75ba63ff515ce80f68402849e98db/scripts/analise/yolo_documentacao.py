"""Audit saved YOLO panels and regenerate protocol reports without inference."""
import argparse,html,io,shutil
from pathlib import Path
import cv2,numpy as np
from matplotlib.figure import Figure
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from scripts.modernos.yolo.dataset import ROOT,INVENTORY,read,save,digest,verify_artifacts
from scripts.modernos.yolo.avaliar import runtime_contract,filtered,THRESHOLDS
from scripts.analise.avaliacao_temporal import evaluate_predictions,paired_bootstrap
from scripts.temporais.executar import annotations

LABELS={'limiarizacao_classico':'Limiar clássico','limiarizacao_hibrido':'Limiar híbrido',
        'blobs_classico':'Blobs clássico','blobs_hibrido':'Blobs híbrido',
        'watershed_classico':'Watershed clássico','watershed_hibrido':'Watershed híbrido'}


def verify_saved_summary(rows,summary):
    actual=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
    if actual!=summary:raise ValueError('saved metrics disagree with predictions')


def gallery_keys(predictions):
    return {(config,r['id']) for config,rows in predictions.items() for r in rows if r.get('visual_sample',True)}


def verify_control_set(controls,expected):
    if len(controls)!=len(expected) or {c['track'] for c in controls}!=set(expected):
        raise ValueError('distinct expected control tracks required')


def audit(batch):
    batch=Path(batch);plan=read(batch/'plano.json');freeze=read(batch/'congelamento.json')
    if plan['runtime']!=runtime_contract() or freeze['runtime']!=plan['runtime']:raise ValueError('runtime changed')
    verify_artifacts(freeze['sources'])
    if digest(plan['weights'])!=plan['weights_sha256']:raise ValueError('weights changed')
    inventory=read(INVENTORY);truth={}
    if plan['phase']=='selection_images':
        for sample in inventory['samples']:
            if sample['split']=='selection':truth[sample['id']]=annotations(sample)
    else:
        for video in inventory['videos']:
            if video['split']!=plan['phase']:continue
            verify_artifacts({video['video_path']:video['video_sha256']})
            for ann in video['annotations']:
                truth[f'{video["participant"]}:{ann["frame_index"]}']=annotations(dict(video,annotation_path=ann['path']))
    rows=read(batch/'predicoes_yolo.json')
    if {r['id']:r['annotations'] for r in rows}!=truth:raise ValueError('original truth/population mismatch')
    if any(any(label!=0 for label in r['labels']) for r in rows):raise ValueError('not single-class output')
    verify_saved_summary(rows,read(batch/'resumo.json'))
    if plan['phase']=='selection_images':
        trials=read(batch/'busca_confianca.json');raw=read(batch/'predicoes_brutas.json')
        if [t['confidence'] for t in trials]!=list(THRESHOLDS):raise ValueError('confidence grid changed')
        for t in trials:verify_saved_summary(filtered(raw,t['confidence']),t['summary'])
        best=min(trials,key=lambda t:(-(t['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0),abs(t['confidence']-.25),t['confidence']))
        if freeze['confidence']!=best['confidence'] or rows!=filtered(raw,freeze['confidence']):raise ValueError('wrong confidence choice')
    elif plan['confidence']!=freeze['confidence']:raise ValueError('threshold changed')
    controls=read(batch/'comparacao.json');index=read(ROOT/'resultados/paineis_pequenos_20261020.json')
    previous=read(ROOT/'analise/auditoria_paineis_pequenos_20261020.json')
    if previous['status']!='complete' or len(controls)!=6:raise ValueError('six audited controls required')
    verify_control_set(controls,set(LABELS))
    for control in controls:
        origin=Path(control['path']);cid=control['condition'];key=control['track']
        if str(origin)!=index['panels'][key+'/'+plan['phase']] or cid!=index['freezes'][key]['winner']:raise ValueError('control changed')
        check=next(c for c in previous['checks'] if c['key']==key+'/'+plan['phase'])
        actual=digest(origin/f'predicoes_{cid}.json')
        if actual!=control['prediction_sha256'] or actual!=check['predictions'][f'predicoes_{cid}.json']:raise ValueError('control not same audited predictions')
        summary=next(t['summary'] for t in read(origin/'resumo.json')['trials'] if t['id']==cid)
        if summary!=control['summary']:raise ValueError('control summary mismatch')
    cards=read(batch/'imagens/manifesto.json')
    expected=gallery_keys({p.stem.removeprefix('predicoes_'):read(p) for p in batch.glob('predicoes_*.json')})
    if {(c['config'],f'{c["participant"]}:{c["frame"]}') for c in cards}!=expected or len(cards)!=len(expected):raise ValueError('gallery mismatch')
    for c in cards:
        pixels=cv2.imdecode(np.fromfile(batch/'imagens'/c['src'],np.uint8),cv2.IMREAD_COLOR)
        if pixels is None or pixels.shape!=(516,1280,3):raise ValueError('corrupt gallery image')
    media=read(batch/'midias.json')
    if len(media)!=(0 if plan['phase']=='selection_images' else 4):raise ValueError('missing video')
    expected_media={f'yolo__video_{v["participant"]}.mp4':v for v in inventory['videos'] if v['split']==plan['phase']}
    if media and {Path(m['path']).name for m in media}!=set(expected_media):raise ValueError('video identities differ')
    for item in media:
        original=expected_media[Path(item['path']).name]
        if item['frames']!=original['frame_count'] or not np.isclose(item['fps'],original['fps']):raise ValueError('video timeline changed')
        if digest(item['path'])!=item['sha256']:raise ValueError('video hash mismatch')
        capture=cv2.VideoCapture(item['path'])
        if int(capture.get(cv2.CAP_PROP_FRAME_COUNT))!=item['frames']:raise ValueError('frame count mismatch')
        if not np.isclose(capture.get(cv2.CAP_PROP_FPS),item['fps']):raise ValueError('encoded FPS mismatch')
        for frame in (0,item['frames']//2,item['frames']-1):
            capture.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,pixels=capture.read()
            if not ok or pixels.shape!=(516,1280,3):raise ValueError('unreadable video')
        capture.release()
    record=dict(status='structural_checked_pending_visual',phase=plan['phase'],samples=len(rows),images=len(cards),
                videos=len(media),frames=sum(m['frames'] for m in media),confidence=freeze['confidence'],
                files={name:digest(batch/name) for name in ('plano.json','resumo.json','comparacao.json','congelamento.json','predicoes_yolo.json')})
    save(batch/'auditoria.json',record);return record


def report(batch):
    batch=Path(batch);plan=read(batch/'plano.json');summary=read(batch/'resumo.json');controls=read(batch/'comparacao.json')
    freeze=read(batch/'congelamento.json');styles=getSampleStyleSheet();styles['Normal'].fontSize=9
    story=[];buffers=[];rows=[('YOLO',summary)]+[(LABELS[c['track']],c['summary']) for c in controls]
    def text(value,style='Normal'):story.extend([Paragraph(html.escape(str(value)),styles[style]),Spacer(1,7)])
    def page(title):story.append(PageBreak());text(title,'Heading1')
    def table(values):
        t=Table([[Paragraph(html.escape(str(v)),styles['Normal']) for v in r] for r in values],hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcecf0')),('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')]))
        story.extend([t,Spacer(1,7)])
    def figure(fig,height=220):
        fig.tight_layout();buf=io.BytesIO();fig.savefig(buf,format='png',dpi=140);buf.seek(0);buffers.append(buf);story.append(Image(buf,width=700,height=height))
    def metric(s):return s['aggregate']['por_grupo']['individuos']
    def fmt(v):return 'N/A' if v is None else f'{v:.4f}'
    phase={'selection_images':'Seleção em imagens','selection':'Vídeos de seleção','final':'Vídeos finais'}[plan['phase']]
    text('YOLO11s | '+phase,'Title')
    text(f'Indivíduos0+2; IoU≥0,50; pareamento exclusivo. Confiança {freeze["confidence"]:.2f}. Mesmos quadros dos seis controles congelados. Sem ajuste no final.')
    fig=Figure(figsize=(10,3));ax=fig.subplots();values=[metric(s)['f1'] for _,s in rows]
    ax.bar([n.replace(' ','\n') for n,_ in rows],values);ax.set_ylim(0,1);ax.set_ylabel('F1 agregado0+2')
    for i,v in enumerate(values):ax.text(i,v+.015,fmt(v),ha='center',fontsize=9)
    figure(fig,190)
    table([['Sistema','TP','FP','FN','Precisão','Recall','F1']]+[[n,*[metric(s)[k] for k in ('tp','fp','fn')],*[fmt(metric(s)[k]) for k in ('precisao','recall','f1')]] for n,s in rows])
    page('Normais e pequenos: cobertura de localização')
    fig=Figure(figsize=(10,3));ax=fig.subplots();x=np.arange(len(rows))
    for c,offset,label in [('0',-.18,'Normais0'),('2',.18,'Pequenos2')]:
        ax.bar(x+offset,[s['aggregate']['cobertura_por_classe'][c]['recall'] or 0 for _,s in rows],width=.36,label=label)
    ax.set_xticks(x,[n.replace(' ','\n') for n,_ in rows]);ax.set_ylim(0,1);ax.set_ylabel('Ocorrências localizadas / anotadas');ax.legend();figure(fig)
    table([['Sistema','Normais localizados / GT','Pequenos localizados / GT']]+[[n,*[f'{s["aggregate"]["cobertura_por_classe"][c]["localizadas"]}/{s["aggregate"]["cobertura_por_classe"][c]["anotacoes"]}' for c in ('0','2')]] for n,s in rows])
    text('GT conta ocorrências por quadro, não indivíduos únicos. YOLO não prevê subtipo0/2: F1 estrito por subtipo e matriz de classificação não se aplicam. Classe1 não é alvo.')
    page('Variação por participante')
    groups=sorted(summary['by_participant']);fig=Figure(figsize=(10,3.5));ax=fig.subplots()
    matrix=np.array([[s['by_participant'][g]['por_grupo']['individuos']['f1'] for _,s in rows] for g in groups])
    im=ax.imshow(matrix,vmin=0,vmax=1,cmap='YlGnBu',aspect='auto');fig.colorbar(im,ax=ax,label='F1 de indivíduos0+2')
    ax.set_xticks(range(len(rows)),[n.replace(' ','\n') for n,_ in rows]);ax.set_yticks(range(len(groups)),groups);ax.set_ylabel('Participante')
    for i in range(len(groups)):
        for j in range(len(rows)):ax.text(j,i,fmt(matrix[i,j]),ha='center',va='center',color='white' if matrix[i,j]>.7 else 'black')
    figure(fig,250)
    table([['Participante','YOLO TP','FP','FN','Pequenos localizados / GT']]+[[g,*[summary['by_participant'][g]['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],str(summary['by_participant'][g]['cobertura_por_classe']['2']['localizadas'])+'/'+str(summary['by_participant'][g]['cobertura_por_classe']['2']['anotacoes'])] for g in groups])
    text('Quadros vizinhos são correlacionados. Quatro participantes limitam a precisão e a generalização.')
    page('Seleção, parâmetros e limites da comparação')
    if (batch/'busca_confianca.json').exists():
        trials=read(batch/'busca_confianca.json');fig=Figure(figsize=(10,2.6));ax=fig.subplots()
        ax.plot([t['confidence'] for t in trials],[metric(t['summary'])['f1'] for t in trials],marker='o')
        ax.axvline(freeze['confidence'],color='orange',linestyle='--');ax.set_xlabel('Confiança');ax.set_ylabel('F1 nas60 imagens');ax.set_ylim(0,1);figure(fig,190)
    else:
        contrasts=[]
        for control in controls:
            counts=[dict(config_id=cid,participant=g,**s['por_grupo']['individuos'])
                    for cid,data in [('yolo',summary),(control['track'],control['summary'])]
                    for g,s in data['by_participant'].items()]
            estimate=paired_bootstrap(counts,control['track'])['yolo']
            contrasts.append(dict(control=control['track'],delta_f1=metric(summary)['f1']-metric(control['summary'])['f1'],**estimate))
        save(batch/'incerteza.json',contrasts)
        table([['YOLO menos controle','Delta F1','IC95% exploratório']]+[[LABELS[c['control']],fmt(c['delta_f1']),str([round(v,4) for v in c['interval_95']])] for c in contrasts])
        text('Bootstrap pareado por participante,2000 réplicas,seed42. Quatro participantes oferecem pouca precisão; o intervalo não corrige seleção adaptativa nem exposição histórica.')
    text('Confiança escolhida exclusivamente nas imagens de seleção; vídeos de seleção e finais preservam o valor. Pesos, código, versões e parâmetros protegidos por hash.')
    text('Inferência1024pixels; NMS IoU0,70; max_det1000. NMS não é o pareamento de avaliação. Modelo: '+Path(plan['weights']).parent.parent.parent.name)
    text('Treino:1312 imagens/9 participantes; validação:444 imagens/3 participantes;17 posições sem anotação excluídas explicitamente. Pré-treino externo e maior supervisão diferem dos híbridos; comparação de sistemas, não ablação causal.')
    text('Dados já expostos historicamente. Este painel não é teste inédito. Ausência de anotação não prova fundo; classe1 permanece não-alvo. Não há rastreamento nem medição isolada de latência.')
    page('Exemplo rastreável e acesso às mídias')
    cards=read(batch/'imagens/manifesto.json');first=next(c for c in cards if c['config']=='yolo')
    text(f'Primeiro exemplo salvo, sem seleção estética: participante {first["participant"]}, quadro {first["frame"]}.')
    story.append(Image(str(batch/'imagens'/first['src']),width=700,height=282))
    text('Anotações à esquerda, detecções à direita. Verde previsto representa indivíduo0/2. Originais:0 verde,1 vermelho,2 azul. Galeria e MP4 em index.html do lote.')
    backup=batch/'documentacao_anterior';backup.mkdir(exist_ok=True)
    if not (backup/'relatorio.pdf').exists():shutil.copy2(batch/'relatorio.pdf',backup/'relatorio.pdf')
    SimpleDocTemplate(str(batch/'relatorio.pdf'),pagesize=landscape(A4),topMargin=30,bottomMargin=30).build(story)
    import pymupdf
    pages=batch/'relatorios'
    generator_hash=digest(__file__)
    archive=ROOT/'scripts/historico/yolo'/generator_hash/'scripts/analise/yolo_documentacao.py'
    archive.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(__file__,archive)
    with pymupdf.open(batch/'relatorio.pdf') as doc:
        for i,p in enumerate(doc):p.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(pages/f'pagina_{i+1:02}.png')
        save(batch/'verificacao_pdf.json',dict(pages=len(doc),sha256=digest(batch/'relatorio.pdf'),visual_review='pending',generator_sha256=generator_hash,generator_archive=str(archive),
            input_sha256={name:digest(batch/name) for name in ('plano.json','resumo.json','comparacao.json','congelamento.json','imagens/manifesto.json')}))
    from scripts.testes.auditar_pequenos_rounds import contacts
    contacts(batch)
    if read(batch/'midias.json'):
        from scripts.testes.auditar_paineis_pequenos import media_contact
        media_contact(batch)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('batch',type=Path);args=parser.parse_args()
    print(audit(args.batch),flush=True);report(args.batch)
