"""Render the independent blobs geometry round from saved evidence."""
import json
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def generate(directory):
    directory = Path(directory)
    data = json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    plan = json.loads((directory/'plano.json').read_text(encoding='utf-8'))
    story = []; buffers = []; styles = getSampleStyleSheet()
    def text(value, style='BodyText'):
        story.extend([Paragraph(value, styles[style]), Spacer(1, 8)])
    def table(rows):
        value = Table(rows, repeatRows=1, hAlign='LEFT')
        value.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17384b')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf3f5'),colors.white])]))
        story.extend([value, Spacer(1, 10)])
    def graph(labels, values, title):
        fig = Figure(figsize=(11, 2.4));ax = fig.subplots()
        bars = ax.bar(labels, values, color='#137d92');ax.bar_label(bars, fmt='%.4f', padding=3)
        ax.set(ylim=(0,1), ylabel='F1 de indivíduos', title=title)
        output = BytesIO();FigureCanvasAgg(fig);fig.savefig(output, format='png', dpi=140, bbox_inches='tight');output.seek(0);buffers.append(output)
        story.extend([Image(output,width=735,height=170),Spacer(1,8)])
    def metric(row):return row['aggregate']['por_grupo']['individuos']
    def number(value):return 'Sem casos' if value is None else f'{value:.4f}'
    text('Blobs + SVM - round1', 'Title');text(escape(plan['hypothesis']))
    text('Seleção exclusivamente no treino: 133 quadros, nove participantes e dois folds fixos separados por participante. Classes 0/2 juntas, IoU >= 0,50, pareamento exclusivo. Somar TP/FP/FN antes de calcular o F1.')
    trials = data['candidates']
    graph([r['id'] for r in trials],[metric(r['oof'])['f1'] for r in trials],'Contraste de margem: F1 fora do fold (OOF)')
    table([['ID','Margem px','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],r['config']['classic']['caixa']['pixels'],*[number(metric(r['oof'])[k]) for k in ('precisao','recall','f1')],*[metric(r['oof'])[k] for k in ('tp','fp','fn')],f"{r['oof']['aggregate']['cobertura_por_classe']['2']['localizadas']}/{r['oof']['aggregate']['cobertura_por_classe']['2']['anotacoes']}"] for r in trials])
    text('Escolha interna: <b>'+data['selected']['id']+'</b>. Primeira condição reproduz o round0; empates mantêm o controle. Detector, atributos, kernel, C e corte permanecem iguais; cada condição refaz o ajuste somente no treino.')
    story.append(PageBreak());text('Comparação externa exploratória', 'Title')
    text('Mesmos 45 quadros dos participantes 12, 30 e 47: 633 ocorrências individuais, 41 pequenas. Controles clássicos salvos do round0, sem nova seleção. Este painel não escolhe a margem. Dados previamente observados; não é teste inédito.')
    rows = data['comparisons'];graph([r['id'] for r in rows],[metric(r)['f1'] for r in rows],'Clássicos, híbrido anterior e round1')
    table([['Condição','Precisão','Recall','F1','TP','FP','FN']]+[[r['id'],*[number(metric(r)[k]) for k in ('precisao','recall','f1')],*[metric(r)[k] for k in ('tp','fp','fn')]] for r in rows])
    text(escape(data['interpretation']))
    story.append(PageBreak());text('Participantes, pequenos e rastreabilidade', 'Title')
    current = data['external'];previous = data['previous_external']
    table([['Vídeo','F1 round0','F1 round1','TP','FP','FN']]+[[v,number(previous['by_video'][v]['por_grupo']['individuos']['f1']),number(a['por_grupo']['individuos']['f1']),*[a['por_grupo']['individuos'][k] for k in ('tp','fp','fn')]] for v,a in current['by_video'].items()])
    a = current['aggregate'];small = a['cobertura_por_classe']['2']
    text(f"Pequenos localizados: {small['localizadas']}/{small['anotacoes']}. F1 aglomerados: {number(a['por_grupo']['aglomerados']['f1'])}. Acurácia 0/2 condicionada aos pares: {number(a['classificacao_individuos']['acuracia_condicional'])}; exclui FP e FN.")
    text('Propostas cobertas no treino (medida intermediária sem pareamento exclusivo): '+escape(json.dumps(data['selected']['coverage'],ensure_ascii=False))+'. Não é recall final; a SVM não recupera uma anotação sem proposta adequada.')
    text('Duas SVMs: aceitação/fundo e classificação. Normalização aprendida apenas no treino de cada fold; negativos homogêneos distantes das anotações, propostas ambíguas excluídas. Mesmos folds do round0: {11,23,36} e {15,19,21,22,35,60}.')
    text('Parâmetros fixos: SimpleBlobDetector, área mínima 32, área máxima 500, limiares 80 a 220 com passo 5, polaridade clara, inércia mínima 0,4; atributos compactos, SVM linear C=10, corte 1. Margem é expansão em pixels por lado, não probabilidade.')
    text('Suporte do ajuste selecionado: '+escape(json.dumps(data['training_counts']))+f". Inferência: {data['seconds']/45:.4f} s/quadro, medição local sem I/O; não representa benchmark isolado.")
    text('Todos os contrastes OOF e as caixas externas foram reavaliados após serialização. Modelo recarregado reproduziu as predições. Código versionado em algoritmos/hibridos/historico e scripts/historico; resultados contêm apenas referências e hashes. Não houve avaliação dos vídeos de seleção/finais.')
    text('Limitações: folds reutilizados, poucos participantes, poucos positivos pequenos e fundo não certificado biologicamente. Nenhuma afirmação de significância estatística. Próximo contraste depende da análise do round1; não foi iniciado automaticamente.')
    def footer(c,d):c.setFont('Helvetica',8);c.drawString(40,20,f'blobs_hibrido | round1 | página {d.page}')
    target = directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
