"""Regenerate the recovery round0 PDF from saved metrics only."""
import json
from pathlib import Path
from io import BytesIO
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors


def report(directory):
    directory=Path(directory);data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,9)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,12)])
    def graph(rows,height=160):
        fig=Figure(figsize=(11,2.6));FigureCanvasAgg(fig);ax=fig.subplots();bars=ax.bar([r['id'] for r in rows],[r['aggregate']['por_grupo']['individuos']['f1'] for r in rows],color='#147d92');ax.bar_label(bars,fmt='%.4f',padding=3);ax.set(ylim=(0,1),ylabel='F1 indivíduos')
        buf=BytesIO();fig.savefig(buf,format='png',dpi=145,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.extend([Image(buf,width=740,height=height),Spacer(1,10)])
    def small(r):
        c=r['aggregate']['cobertura_por_classe']['2'];return f"{c['localizadas']}/{c['anotacoes']}"
    def metric_table(rows):
        table([['Configuração','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],*[f"{r['aggregate']['por_grupo']['individuos'][k]:.4f}" for k in ('precisao','recall','f1')],*[str(r['aggregate']['por_grupo']['individuos'][k]) for k in ('tp','fp','fn')],small(r)] for r in rows])
    internal=[{'id':t['id'],**t['summary']} for t in data['internal']]
    selected=data['decision']['selected']
    text('Blobs híbrido | novo round0 | recuperação','Title')
    text('Quatro condições fixas: r0c01 controle do round5; r0c02/r0c03/r0c04 adicionam blobs escuros com margem 2/6/10. Sem negativos difíceis revisados, mineração desativada. Mesmos 133 quadros de nove participantes de treino.')
    graph(internal);metric_table(internal)
    text('<b>Escolha interna:</b> '+selected+'. Fronteira de Pareto: '+', '.join(data['decision']['frontier'])+'. F1 maior sem perda de recall total/pequenos contra controle; empates não resolvidos mantêm controle. Nenhuma promoção automática.')
    nested={'id':'Regra aninhada',**data['nested']};metric_table([nested])
    text('As quatro barras usam LOGO de todo o treino para escolha. A última linha avalia a regra de seleção com LOGO aninhado: cada participante ficou fora da escolha e do ajuste que o avaliou. Não confundir desempenho da regra com o de uma configuração fixa.')
    story.append(PageBreak());text('Comparação externa descritiva','Title')
    text('Mesmos 45 quadros dos participantes 12, 30 e 47. Painel historicamente observado, não teste inédito. Não usado para escolher configuração. Cinco clássicos recalculados. Controle híbrido reproduziu exatamente as caixas/classes do round5 anterior.')
    rows=data['external']+data['classics'];graph(rows);metric_table(rows)
    text('Indivíduos = classes 0 e 2; IoU >= 0,50, pareamento exclusivo. Somar TP/FP/FN antes das métricas. Troca 0/2 conta como localização, mas é erro de classificação. Aglomerados avaliados à parte. Superioridade exige confirmar F1 e recall/pequenos contra os controles; não está implícita em liderar a busca interna.')
    story.append(PageBreak());text('Participantes, pequenos e suporte de treino','Title')
    table([['Modelo','Participante','F1','TP','FP','FN','Pequenos']]+[[r['id'],v,f"{s['por_grupo']['individuos']['f1']:.4f}",*[str(s['por_grupo']['individuos'][k]) for k in ('tp','fp','fn')],f"{s['cobertura_por_classe']['2']['localizadas']}/{s['cobertura_por_classe']['2']['anotacoes']}"] for r in data['external'] for v,s in r['by_video'].items()])
    table([['Modelo','Positivos normais','Aglomerados','Pequenos','Negativos']]+[[r['id'],*[str(r['counts'][str(c)]) for c in (0,1,2,3)]] for r in data['external']])
    text('Suporte refere-se a propostas, não a indivíduos únicos. Classes ausentes e grupos usados nos ajustes estão em selecao_interna.json. O classificador usa fallback explícito quando só há uma classe positiva. Frames do mesmo participante nunca atravessam treino e validação.')
    story.append(PageBreak());text('Verificação, revisão de negativos e continuidade','Title')
    table([['Modelo','F1 aglomerados','Acurácia condicional 0/2']]+[[r['id'],str(r['aggregate']['por_grupo']['aglomerados']['f1']),str(r['aggregate']['classificacao_individuos']['acuracia_condicional'])] for r in data['external']])
    text('Acurácia condicional exclui perdas e falsos positivos. F1 agregado e cobertura de propostas não são equivalentes. O histórico de exposição dos dados permanece apesar do aninhamento.')
    text(f"Foram realizados {data['fits']} ajustes de pipeline (até180 aninhados e quatro completos). Cada pipeline pode ajustar dois classificadores. Modelos recarregados reproduzem predições em45 quadros por condição; predições serializadas reavaliadas; controle OOF e externo reproduzido; hashes de originais/fontes preservados.")
    text(f"Revisão: {data['review_count']} candidatos, até dois por participante, disponíveis em revisao_negativos/index.html. A caixa laranja é a proposta; todos começam pendentes. Ausência de anotação não prova fundo. Apenas decisões humanas explicitamente negativas poderão entrar em uma etapa futura de mineração. Esta revisão não alterou o treinamento apresentado.")
    images=sorted((directory/'revisao_negativos').glob('*.png'))[:3]
    if images:story.extend([Table([[Image(str(p),width=230,height=172.5) for p in images]]),Spacer(1,10)])
    text('Fontes e parâmetros: plano.json. Predições: predicoes_*.json. Modelos: algoritmos/hibridos/modelos/blobs/round0/'+directory.name+'/r0cXX. PDF automático no fechamento, regenerável sem novo treinamento. Este ciclo encerra-se no round0; não houve vídeos nem exclusão de resultados antigos.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,20,f'blobs | recuperação aninhada | round0 | página {doc.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
