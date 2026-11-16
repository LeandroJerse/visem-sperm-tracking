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
    story.append(PageBreak());text('Leitura dos resultados','Title')
    for section in d['sections']:
        rows=section['results']
        if not rows:continue
        control=rows[0];leader=max(rows,key=lambda r:r['summary']['aggregate']['principal']['por_classe']['0']['f1'] or 0)
        before=control['summary']['aggregate']['principal']['por_classe']['0'];after=leader['summary']['aggregate']['principal']['por_classe']['0']
        text(section['title'],'Heading2')
        text(f"Referência da tabela: {control['id']}; maior F1 observado: {leader['id']}. F1 {fmt(before['f1'])} → {fmt(after['f1'])}; precisão {fmt(before['precisao'])} → {fmt(after['precisao'])}; recall {fmt(before['recall'])} → {fmt(after['recall'])}.")
        text(f"Variações de contagem em relação à referência: TP {after['tp']-before['tp']:+d}, FP {after['fp']-before['fp']:+d}, FN {after['fn']-before['fn']:+d}. Um ganho de F1 pode vir da redução de falsos positivos, mesmo com perda de indivíduos detectados.")
    text('Esses contrastes são descritivos. O painel externo e os vídeos finais não selecionam parâmetros; o campeão dos vídeos finais permanece aquele congelado na seleção. O máximo de uma busca interna é otimista e não substitui a avaliação aninhada.')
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
        text('Controle: modelo anterior. Alvo: SVM binário especializado na classe 0. Corte é o limiar do escore; NMS remove caixas sobrepostas. Nenhum negativo da revisão humana foi acrescentado neste ciclo.')
        rows=[['ID','Tipo','Propostas','Atributos','Kernel','C','Revisão','Corte','NMS']]
        for condition in conditions[start:start+18]:
            options=condition.get('options',{})
            rows.append([condition.get('id','—'),condition.get('kind','—'),condition.get('pool','—'),options.get('features','—'),options.get('kernel','—'),options.get('C','—'),'sim' if condition.get('review') else 'não',condition.get('threshold','—'),condition.get('nms','—')])
        table(rows)
    if conditions:
        story.append(PageBreak());text('Como interpretar os parâmetros e o treinamento','Title')
        table([['Conjunto de propostas','Fração da distância para sementes','Área mínima (px²)'],['base','0,75','120'],['seed50','0,50','120'],['area60','0,75','60'],['seed50_area60','0,50','60']])
        text('As quatro variantes preservam os demais parâmetros do watershed de referência: objetos claros, Otsu com deslocamento -10, fechamento retangular 5 uma vez e área máxima de 5000 px². A fração menor aumenta a região admitida como semente; isso não garante separar mais indivíduos.')
        text('Atributos compact: 20 medidas; HOG: 308 medidas. C regula a penalização dos erros do SVM. O corte atua no escore de decisão, não em uma probabilidade. NMS é o limiar de sobreposição para suprimir caixas redundantes.')
        text('Treino binário: classe 0 positiva; classes 1/2 e fundo negativos. As anotações originais não são alteradas. Normalização e SVM com pesos balanceados são ajustados somente no treino de cada fold: oito participantes no LOGO externo, sete nos ajustes internos aninhados e nove no ajuste completo para seleção/vídeos.')
        text('LOGO: um participante fica fora do treino por vez. No round5, a avaliação aninhada escolhe a condição dentro dos demais participantes e mede no participante externo ao fold. A lista candidata foi definida por rounds anteriores sobre esses mesmos dados: a avaliação aninhada não valida uma busca completamente inédita.')
    if d.get('participant_result'):
        story.append(PageBreak());text('Precisão, recall e F1 por participante','Title')
        result=d['participant_result'];videos=list(result['by_video']);fig=Figure(figsize=(10,3.2));FigureCanvasAgg(fig);ax=fig.subplots()
        for offset,key,label,color in [(-.25,'precisao','Precisão','#3978ad'),(0,'recall','Recall','#dc8c32'),(.25,'f1','F1','#147d92')]:
            ax.bar([i+offset for i in range(len(videos))],[result['by_video'][v]['principal']['por_classe']['0'][key] or 0 for v in videos],width=.25,label=label,color=color)
        ax.set_xticks(range(len(videos)),videos);ax.set(ylim=(0,1),xlabel='Participante',ylabel='Classe 0');ax.legend()
        buf=BytesIO();fig.savefig(buf,format='png',dpi=130,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.append(Image(buf,width=725,height=235))
        text('Cada barra usa as contagens do respectivo participante. O F1 agregado do relatório soma TP/FP/FN e não é a média dessas barras. Dados historicamente observados.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f"Classe 0 | {directory.parent.name} | página {doc.page}")
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
