"""Saved-result report for the fixed reviewed-negative contrast."""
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
    directory=Path(directory);data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,10)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,12)])
    def graph(rows):
        fig=Figure(figsize=(10,2.4));FigureCanvasAgg(fig);ax=fig.subplots()
        bars=ax.bar([r['id'] for r in rows],[r['aggregate']['por_grupo']['individuos']['f1'] for r in rows],color='#147d92');ax.bar_label(bars,fmt='%.4f');ax.set(ylim=(0,1),ylabel='F1 indivíduos')
        b=BytesIO();fig.savefig(b,format='png',dpi=150,bbox_inches='tight');b.seek(0);buffers.append(b);story.extend([Image(b,width=730,height=170),Spacer(1,10)])
    def metrics(rows):
        values=[]
        for r in rows:
            m=r['aggregate']['por_grupo']['individuos'];s=r['aggregate']['cobertura_por_classe']['2']
            values.append([r['id'],*[f'{m[k]:.4f}' for k in ('precisao','recall','f1')],*[m[k] for k in ('tp','fp','fn')],f"{s['localizadas']}/{s['anotacoes']}"])
        table([['Configuração','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+values)
    text('Blobs híbrido | round1 | negativos revisados','Title')
    text('Contraste fixo: r1c01 reproduz a recuperação margem 6 (r0c03); r1c02 acrescenta uma passagem de mineração humana. Mesmos HOG, SVM linear C=1, cortes e propostas. 16 negativos confirmados; dois possíveis indivíduos excluídos dos negativos.')
    text('LOGO: 133 quadros, nove participantes, sem busca de parâmetros. Cada participante é avaliado por modelo treinado apenas nos outros oito. A seleção prévia dos recortes usou modelo de todo o treino: análise exploratória, sem alegar independência completa.')
    graph(data['internal']);metrics(data['internal'])
    text('Critério previamente mantido: aumento de F1 sem queda de recall total e de pequenos. Resultado do contraste: '+str(data['criterion_passed'])+'. Nenhuma promoção automática.')
    text('r0c01_ref é o controle sem recuperação, reutilizado do round0. Indivíduos = classes 0 e 2; aglomerados separados; IoU >= 0,50 com pareamento exclusivo. F1 calculado após somar TP/FP/FN.')
    story.append(PageBreak());text('Comparação externa descritiva','Title')
    text('45 quadros dos participantes 12, 30 e 47, historicamente expostos. Não usados para escolher parâmetros. Clássicos e r0c01_ref reutilizados do round0, com origem e hashes registrados. r1c01/r1c02 avaliados nesta execução.')
    graph(data['external']+data['classics']);metrics(data['external']+data['classics'])
    story.append(PageBreak());text('Participantes e efeito da revisão','Title')
    for key,title in [('internal','LOGO'),('external','Externo')]:
        rows=[['Painel','Participante','F1 sem','F1 com','Δ FP','Δ TP','Pequenos sem/com']]
        a,b=data[key][:2]
        for group in a['by_video']:
            x=a['by_video'][group];y=b['by_video'][group];m=x['por_grupo']['individuos'];n=y['por_grupo']['individuos']
            rows.append([title,group,f"{m['f1']:.4f}",f"{n['f1']:.4f}",n['fp']-m['fp'],n['tp']-m['tp'],f"{x['cobertura_por_classe']['2']['localizadas']}/{y['cobertura_por_classe']['2']['localizadas']}"])
        table(rows)
    text('Cada linha usa os mesmos quadros e anotações nas duas condições. Pequenos sem/com mostra a quantidade localizada em cada condição, não uma fração. Nenhuma estimativa de significância baseada em quadros correlacionados.')
    story.append(PageBreak());text('Auditoria, classificação e limites','Title')
    rows=[['Painel','Modelo','F1 aglomerados','Acurácia 0/2 condicionada']]
    for panel in ('internal','external'):
        for r in data[panel][:2]:
            a=r['aggregate'];v=a['classificacao_individuos']['acuracia_condicional']
            rows.append([panel,r['id'],f"{a['por_grupo']['aglomerados']['f1']:.4f}",'indefinida' if v is None else f'{v:.4f}'])
    table(rows)
    table([['Participante excluído','Negativos incorporados','Grupos de treino']]+[[f['held_out'],f['mining']['mined'],', '.join(f['mining']['groups'])] for f in data['folds']])
    text(f"{data['fits']} ajustes de pipeline; no modelo completo foram incorporados {data['complete_mined']} negativos. Normalização ajustada dentro do treino. Controles OOF e externo reproduzidos; JSON reavaliados e modelos recarregados conferidos. Hashes de fontes e originais verificados.")
    text('As respostas humanas não modificam as anotações originais. Os 16 exemplos são um lote pequeno, concentrado no primeiro quadro de oito participantes. Não representam toda a diversidade de falsos positivos. n011/n012 permanecem suspeitas, sem criação automática de rótulos positivos. Acurácia condicional exclui perdas e falsos positivos.')
    text('Plano: plano.json. Métricas: resumo.json. Predições e traços: predicoes_*.json e folds.json. Código preservado nos históricos; modelos em algoritmos/hibridos/modelos/blobs/round1. Sem vídeos, novos parâmetros ou exclusão de resultados nesta etapa.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f'blobs | round1 | revisão humana | página {doc.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
