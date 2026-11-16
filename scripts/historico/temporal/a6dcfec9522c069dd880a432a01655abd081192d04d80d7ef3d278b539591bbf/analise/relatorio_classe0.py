"""Reusable class-specific PDF, keeping internal and external evidence separate."""
from io import BytesIO
from pathlib import Path
import json
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors


def report(directory):
    directory=Path(directory);d=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(s,style='BodyText'):story.extend([Paragraph(s,styles[style]),Spacer(1,8)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,10)])
    def fmt(x):return '—' if x is None else f'{x:.4f}'
    for section in d['sections']:
        rows=section['results']
        for start in range(0,len(rows),9):
            chunk=rows[start:start+9]
            if story:story.append(PageBreak())
            text(d['title'],'Title');text(section['title'],'Heading2');text(section['description'])
            fig=Figure(figsize=(10,2));FigureCanvasAgg(fig);ax=fig.subplots()
            values=[r['summary']['aggregate']['principal']['por_classe']['0']['f1'] for r in chunk]
            bars=ax.bar([r['id'] for r in chunk],[v or 0 for v in values],color='#147d92');ax.bar_label(bars,labels=[fmt(v) for v in values],fontsize=9);ax.set(ylim=(0,1),ylabel='F1 classe 0')
            buf=BytesIO();fig.savefig(buf,format='png',dpi=130,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.append(Image(buf,width=725,height=145))
            body=[]
            for r in chunk:
                a=r['summary']['aggregate']['principal']['por_classe'];m=a['0']
                body.append([r['id'],*[fmt(m[k]) for k in ('precisao','recall','f1')],*[m[k] for k in ('tp','fp','fn')],fmt(a['1']['f1']),fmt(a['2']['f1'])])
            table([['Configuração','Precisão 0','Recall 0','F1 0','TP 0','FP 0','FN 0','F1 1','F1 2']]+body)
            text('IoU ≥ 0,50, pareamento exclusivo e mesma classe. Trocas 0/2 não são TP da classe 0. Contagens somadas antes das métricas. Classes 1 e 2 mantidas na referência.')
    story.append(PageBreak());text('Condições, participantes e limites','Title')
    text(d.get('decision_text','Sem promoção automática.'))
    for line in d.get('notes',[]):text(line)
    if d.get('participant_result'):
        r=d['participant_result'];table([['Participante','Precisão 0','Recall 0','F1 0','TP','FP','FN']]+[[v,*[fmt(s['principal']['por_classe']['0'][k]) for k in ('precisao','recall','f1')],*[s['principal']['por_classe']['0'][k] for k in ('tp','fp','fn')]] for v,s in r['by_video'].items()])
    conditions=d.get('conditions',[])
    if not conditions and (directory/'plano.json').exists():
        plan=json.loads((directory/'plano.json').read_text(encoding='utf-8'))
        conditions=[dict(item['condition'],id=item['id']) for item in plan.get('models',[])]
    for start in range(0,len(conditions),18):
        story.append(PageBreak());text('Parâmetros das configurações','Title')
        text('Controle: modelo anterior. Alvo: SVM binário especializado na classe 0. Corte é o limiar do escore; NMS remove caixas sobrepostas. Revisão indica inclusão dos negativos humanos compatíveis com as anotações.')
        rows=[['ID','Tipo','Propostas','Atributos','Kernel','C','Revisão','Corte','NMS']]
        for condition in conditions[start:start+18]:
            options=condition.get('options',{})
            rows.append([condition.get('id','—'),condition.get('kind','—'),condition.get('pool','—'),options.get('features','—'),options.get('kernel','—'),options.get('C','—'),'sim' if condition.get('review') else 'não',condition.get('threshold','—'),condition.get('nms','—')])
        table(rows)
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f"Classe 0 | {directory.parent.name} | página {doc.page}")
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
