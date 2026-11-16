"""Round PDFs rendered solely from saved experimental evidence."""
from pathlib import Path
from io import BytesIO
import json
import hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4


def generate_report(directory, revision=False):
    directory=Path(directory); target=directory/'relatorio.pdf'
    if target.exists():
        if not revision:raise FileExistsError(target)
        import shutil
        history=directory/'revisoes_pdf';history.mkdir(exist_ok=True)
        old_hash=hashlib.sha256(target.read_bytes()).hexdigest()[:12]
        shutil.copy2(target,history/f'relatorio_{old_hash}.pdf')
        shutil.copy2(directory/'relatorio_pdf.json',history/f'proveniencia_{old_hash}.json')
    source=directory/'summary.json'; data=json.loads(source.read_text(encoding='utf-8'))
    root=directory.parent; results=data['results']; styles=getSampleStyleSheet(); story=[]; buffers=[]
    def text(value,style='BodyText'):
        story.append(Paragraph(value,styles[style]));story.append(Spacer(1,7))
    def table(rows,widths=None):
        t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),
          ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
          ('FONTSIZE',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
          ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white]),
          ('GRID',(0,0),(-1,-1),.2,colors.lightgrey)]))
        story.append(t);story.append(Spacer(1,10))
    def graph(fig,width=740,height=270):
        buffer=BytesIO();FigureCanvasAgg(fig);fig.savefig(buffer,format='png',dpi=140,bbox_inches='tight')
        buffer.seek(0);buffers.append(buffer);story.append(Image(buffer,width=width,height=height))
    def metric(item): return item['aggregate']['por_grupo']['individuos']
    def num(value): return 'SC' if value is None else f'{value:.3f}'
    def label(item): return item['family']+'/'+item.get('variant',item['id'])
    text(f"Híbridos v2 — {directory.name}",'Title')
    text('Foco: detecção de indivíduos • classes 0 e 2 juntas • IoU ≥ 0,50 • pareamento exclusivo')
    text('Painel de desenvolvimento: 45 quadros dos participantes 12, 30 e 47. Treino separado por participante. Dados já observados historicamente; este relatório não é avaliação em teste inédito.')
    table([['Método / configuração','F1 treino OOF','F1 painel','Precisão','Recall','TP','FP','FN']]+
          [[label(r),num(metric(r['cv'])['f1']) if 'cv' in r else '—',num(metric(r)['f1']),
            num(metric(r)['precisao']),num(metric(r)['recall']),str(metric(r)['tp']),str(metric(r)['fp']),str(metric(r)['fn'])] for r in results],
          [215,85,75,75,75,65,65,65])
    text('OOF = predições fora do fold no treino, usadas para escolher parâmetros. F1 = 2TP/(2TP+FP+FN), calculado após somar contagens; não é a média dos quadros. SC significa sem casos.')
    if data.get('analysis'): text(data['analysis'])
    story.append(PageBreak());text('Comparação de detecção','Title')
    winners=list(data.get('winners',{}).values()) or results
    fig=Figure(figsize=(11,4));ax=fig.subplots()
    x=np.arange(len(winners));width=.24
    for offset,key,title,color in [(-1,'f1','F1','#146b8c'),(0,'precisao','Precisão','#44a382'),(1,'recall','Recall','#dda53a')]:
        ax.bar(x+offset*width,[metric(r)[key] or 0 for r in winners],width,label=title,color=color)
    baseline=json.loads((root/'round0/summary.json').read_text(encoding='utf-8'))['results']
    best=max(metric(r)['f1'] or 0 for r in baseline)
    ax.axhline(best,color='#9d3041',ls='--',label=f'Melhor clássico no painel: {best:.3f}')
    ax.set_xticks(x,[label(r) for r in winners],rotation=30 if len(winners)>4 else 0,ha='right' if len(winners)>4 else 'center')
    ax.set_ylim(0,1.05);ax.set_ylabel('Pontuação');ax.legend(loc='upper right',fontsize=8);ax.grid(axis='y',alpha=.2)
    graph(fig)
    text('Nos rounds com escolha, o gráfico mostra os vencedores pela validação interna do treino. A linha é o máximo observado entre 15 clássicos no mesmo painel; não corresponde ao melhor resultado histórico em outro conjunto.')
    story.append(PageBreak());text('Variação entre participantes','Title')
    videos=['12','30','47'];matrix=np.array([[r['by_video'][v]['por_grupo']['individuos']['f1'] or 0 for v in videos] for r in winners])
    fig=Figure(figsize=(11,4));ax=fig.subplots();im=ax.imshow(matrix,vmin=0,vmax=1,cmap='Blues',aspect='auto')
    ax.set_xticks(range(3),videos);ax.set_yticks(range(len(winners)),[label(r) for r in winners]);ax.set_xlabel('Participante / vídeo')
    for i in range(len(winners)):
        for j in range(3): ax.text(j,i,f'{matrix[i,j]:.3f}',ha='center',va='center',color='white' if matrix[i,j]>.6 else 'black')
    fig.colorbar(im,ax=ax,label='F1 de indivíduos');graph(fig)
    text('Quadros do mesmo participante são dependentes. Três participantes são insuficientes para uma conclusão estatística forte. O agregado pode ocultar queda em um participante.')
    table([['Método','Pequenos localizados / anotados','F1 aglomerados','Tempo total (s)']]+
          [[label(r),f"{r['aggregate']['cobertura_por_classe']['2']['localizadas']} / {r['aggregate']['cobertura_por_classe']['2']['anotacoes']}",
            num(r['aggregate']['por_grupo']['aglomerados']['f1']),f"{r.get('seconds',0):.2f}"] for r in winners])
    if data['round']==3:
        story.append(PageBreak());text('Curva de aprendizado','Title')
        fig=Figure(figsize=(11,4));ax=fig.subplots()
        for family in sorted({r['family'] for r in results}):
            group=sorted([r for r in results if r['family']==family and r.get('variant')!='expanded_mined'],key=lambda r:r['training_frames'])
            ax.plot([r['training_frames'] for r in group],[metric(r)['f1'] for r in group],'-o',label=family)
            mined=[r for r in results if r['family']==family and r.get('variant')=='expanded_mined']
            if mined:ax.scatter([r['training_frames'] for r in mined],[metric(r)['f1'] for r in mined],marker='x',s=80,label=family+' + mineração')
        ax.set_xlabel('Quadros de treino');ax.set_ylabel('F1 no mesmo painel');ax.set_ylim(0,1);ax.legend();ax.grid(alpha=.2);graph(fig)
        text('Mais quadros não significam mais participantes independentes. OOF usa os mesmos 133 quadros de avaliação interna. Cruzes indicam mineração; pontos sobrepostos significam resultados iguais. Estruturas ambíguas não foram usadas como negativos difíceis.')
    coverage_path=directory/'candidate_coverage.json'
    if coverage_path.exists():
        story.append(PageBreak());text('Cobertura antes da classificação','Title')
        coverage=json.loads(coverage_path.read_text(encoding='utf-8'))
        table([['Método / variante','Propostas','Indivíduos alcançáveis','Recall máximo das propostas','TP após pipeline']]+
              [[r['family']+'/'+r['id'],str(r['candidate_count']),str(r['reachable_individuals']),num(r['candidate_recall']),str(r['final_tp'])] for r in coverage])
        text('Alcançável: anotação de indivíduo com pareamento geométrico possível entre todas as propostas, antes de rejeição e classe. É um limite de cobertura deste gerador, não desempenho de um modelo oráculo utilizável. Caixas e IoU são os mesmos da avaliação.')
    if data['round']==0:
        story.append(PageBreak());text('Auditoria de negativos','Title')
        text('Candidatos sem correspondência continham estruturas visíveis: não foram automaticamente chamados de fundo. A política inicial restringe negativos a regiões homogêneas afastadas das caixas anotadas. A inspeção visual não certifica ausência biológica.')
        for name in ('negative_audit.png','smooth_negative_audit.png'):
            path=directory/name
            if path.exists():
                from PIL import Image as PILImage
                with PILImage.open(path) as p: w,h=p.size
                factor=min(700/w,390/h)
                story.append(Image(str(path),width=w*factor,height=h*factor));story.append(PageBreak())
    if data['round']>0:
        import cv2
        from matplotlib.patches import Rectangle
        manifest=json.loads((root/'round0/manifest.json').read_text(encoding='utf-8'))['sources']
        evidence=[]
        for item in winners:
            variant=item.get('variant',item['id'])
            prediction_path=directory/item['family']/variant/'predictions.json'
            if data['round']==5:prediction_path=directory/item['family']/'predictions.json'
            if not prediction_path.exists():continue
            predictions=json.loads(prediction_path.read_text(encoding='utf-8'))
            story.append(PageBreak());text(f"Inspeção fixa — {item['family']}",'Title')
            fig=Figure(figsize=(12,5));axes=fig.subplots(1,3)
            for ax,video in zip(axes,('12','30','47')):
                row=next(r for r in predictions if r['video_id']==video and r['frame']==0)
                entry=next(s for s in manifest if s['video_id']==video and s['frame']==0)
                path=Path(entry['image']);raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=entry['image_sha256']:raise ValueError('inspection image changed')
                picture=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
                ax.imshow(cv2.cvtColor(picture,cv2.COLOR_BGR2RGB))
                matched={p['indice_deteccao'] for p in row['evaluation']['pares']}
                for index,(x,y,w,h) in enumerate(row['boxes']):
                    ax.add_patch(Rectangle((x,y),w,h,fill=False,lw=.7,edgecolor='#21a5ff' if index in matched else '#ff3f3f'))
                annotation_path=Path(entry['annotation']);annotation_raw=annotation_path.read_bytes()
                if hashlib.sha256(annotation_raw).hexdigest()!=entry['annotation_sha256']:raise ValueError('inspection annotation changed')
                from scripts.limiarizacao.inspecionar_imagem import ler_anotacoes
                height,width=picture.shape[:2]
                for ann in ler_anotacoes(annotation_raw):
                    w,h=ann['caixa_largura_norm']*width,ann['caixa_altura_norm']*height
                    x,y=ann['caixa_centro_x_norm']*width-w/2,ann['caixa_centro_y_norm']*height-h/2
                    ax.add_patch(Rectangle((x,y),w,h,fill=False,lw=.6,ls='--',edgecolor='#3dff60'))
                ax.set_title(f'Vídeo {video}, quadro 0',fontsize=10);ax.axis('off')
                evidence.append({'image':str(path),'sha256':entry['image_sha256'],'annotation_sha256':entry['annotation_sha256']})
            graph(fig,height=320)
            text('Verde tracejado: anotações. Azul: detecções pareadas. Vermelho: detecções sem par. Os mesmos três quadros são mostrados em todas as rodadas, sem seleção por aparência favorável. Estruturas visíveis não anotadas podem aparecer como falsas detecções pelo protocolo.')
        (directory/'inspection_sources.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    comparisons_path=directory/'comparisons.json'
    if comparisons_path.exists():
        story.append(PageBreak());text('Diferenças pareadas e sensibilidade','Title')
        comparisons=json.loads(comparisons_path.read_text(encoding='utf-8'))
        table([['Método','Referência','Delta F1 (pp)','Intervalo exploratório 95% (pp)']]+
              [[family,c['against_best_classic']['reference'],f"{100*c['against_best_classic']['difference']:.2f}",
                ' a '.join(f'{100*v:.2f}' for v in c['against_best_classic']['interval_95'])] for family,c in comparisons.items()])
        text('Reamostragem pareada de participantes, 3.000 repetições, seed 42. Com apenas três participantes e seleção múltipla em dados já observados, o intervalo é exploratório e não comprova superioridade estatística. PP = pontos percentuais.')
        table([['Método','Sem participante 12','Sem participante 30','Sem participante 47']]+
              [[family,*[f"{100*c['against_best_classic']['leave_one_out'][g]:.2f} pp" for g in ('12','30','47')]] for family,c in comparisons.items()])
        text('Retirar um participante mostra dependência da composição do painel. Não é um novo treinamento nem uma nova seleção.')
    text('Procedência e interpretação','Heading1')
    text('As configurações, predições por quadro, modelos e hashes estão junto deste PDF. Os clássicos originais e as anotações não foram alterados. Classes raras ausentes em um fold são registradas nos arquivos de treinamento, sem fabricar suporte.')
    text('O corte do SVM é uma margem de decisão, não uma probabilidade. Melhor classificação entre candidatos encontrados não demonstra maior cobertura. Sempre interpretar precisão, recall e contagens em conjunto.')
    text(f'Fonte: {source.name} • SHA-256: {hashlib.sha256(source.read_bytes()).hexdigest()}')
    def footer(canvas,document):
        canvas.setFont('Helvetica',8);canvas.drawString(30,18,f'Híbridos v2 | {directory.name} | desenvolvimento');canvas.drawRightString(810,18,str(document.page))
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=30,rightMargin=30,topMargin=25,bottomMargin=32).build(story,onFirstPage=footer,onLaterPages=footer)
    (directory/'relatorio_pdf.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'pdf_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2),encoding='utf-8')
    return target


if __name__=='__main__':
    import sys
    print(generate_report(sys.argv[1]))
