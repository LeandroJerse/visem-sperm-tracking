"""Technical correction report, rebuilt exclusively from saved verification."""
import json
from pathlib import Path
from io import BytesIO
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parents[2]


def report():
    data=json.loads((ROOT/'analise/verificacao_propostas_blobs_recuperacao.json').read_text(encoding='utf-8'))
    checked=json.loads((ROOT/'analise/verificacao_codigo_blobs_recuperacao.json').read_text(encoding='utf-8'))
    plan=json.loads((ROOT/checked['current_plan']).read_text(encoding='utf-8'))
    target=ROOT/'analise/relatorio_correcao_blobs.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):
        story.extend([Paragraph(value,styles[style]),Spacer(1,9)])
    def table(rows):
        item=Table(rows,repeatRows=1,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),
            ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),
            ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([item,Spacer(1,12)])
    text('Blobs: correções de propostas, treino e seleção','Title')
    text('Conferência técnica de 05/10/2026. Não é um novo round nem uma validação de desempenho do SVM. Modelos, resultados anteriores e dados originais preservados.')
    text('Pergunta: a recuperação escura oferece caixas adequadas para pequenos de mais participantes, mantendo as propostas claras? Quatro condições fixadas antes da execução; 133 quadros de nove participantes de treino, 532 avaliações de propostas. Nenhuma imagem externa ou vídeo foi avaliado.')
    names=list(data['totals']);labels=['Controle','Escuro: margem 2','Escuro: margem 6','Escuro: margem 10']
    totals=[data['totals'][n] for n in names]
    fig=Figure(figsize=(11,3));FigureCanvasAgg(fig);left,right=fig.subplots(1,2)
    bars=left.bar(labels,[t['coverage']['2']['covered'] for t in totals],color='#147d92')
    left.bar_label(bars,padding=3);left.set(ylim=(0,100),ylabel='Pequenos com proposta / 93',title='Cobertura antes do SVM')
    bars=right.bar(labels,[t['proposals'] for t in totals],color='#b87640')
    right.bar_label(bars,padding=3);right.set(ylim=(0,32000),ylabel='Propostas nos 133 quadros',title='Custo: mais candidatos a filtrar')
    for axis in (left,right):axis.tick_params(axis='x',rotation=15,labelsize=8)
    fig.tight_layout();buffer=BytesIO();fig.savefig(buffer,format='png',dpi=150);buffer.seek(0);buffers.append(buffer)
    story.extend([Image(buffer,width=740,height=195),Spacer(1,10)])
    table([['Condição','Normais / 2.872','Pequenos / 93','Propostas','Grupos com positivos pequenos']]+
          [[labels[i],str(t['coverage']['0']['covered']),str(t['coverage']['2']['covered']),str(t['proposals']),str(len(t['small_positive_participants']))] for i,t in enumerate(totals)])
    text('<b>Resultado:</b> margem 6 elevou a cobertura de pequenos de 7 para 78, com positivos em sete participantes, antes um. Porém quadruplicou aproximadamente o número de propostas. A cobertura exige alguma caixa com IoU >= 0,50 e admite sobreposição não exclusiva: <b>não é recall nem F1 final</b>. A configuração não foi promovida.')
    story.append(PageBreak())
    text('Como o código e a seleção foram corrigidos','Title')
    text('<b>Propostas:</b> base clara e recuperação escura têm geometria e cotas separadas. Caixas idênticas são deduplicadas com prioridade da base. Cortes de aceitação separados por passagem, seguidos de NMS conjunto. Apenas Blobs; sem fusão com limiarização ou watershed.')
    text('<b>Treinamento:</b> mineração de negativos difíceis limitada aos participantes de treino do fold. Exige revisão identificada, hashes de imagem/anotação e caixa correspondente; mantém exclusão de regiões ambíguas. Reajusta normalização e SVM após mineração. Não há negativos difíceis revisados disponíveis nesta base: a grade atual desativa essa condição, sem rotular automaticamente objetos não anotados.')
    text('<b>Escolha:</b> registrar a fronteira de Pareto em F1, recall total e recall de pequenos. Não descartar alternativas de pesquisa apenas porque não lideram F1. Seleção automática só avança com F1 maior e sem perdas de recall em relação ao controle; empates sem resolução mantêm o controle. Nenhum novo peso de métricas.')
    text('<b>Avaliação:</b> LOGO aninhado por participante. Escolher somente dentro dos participantes internos; avaliar depois no participante externo ao fold. A escolha final usa LOGO de todo o treino separadamente. Reutilização apenas dentro da chamada para conjuntos de treino e configurações idênticos: limite da grade sem mineração reduzido de 333 para '+str(plan['nested_fit_upper_bound_without_mining'])+' ajustes. A exposição histórica dos dados permanece.')
    table([['Estado','Evidência'],['Implementado e testado',str(checked['tests'])+' testes; integração treino/inferência/serialização; folds disjuntos'],
           ['Conferido na base real','532 avaliações de propostas; 207 fontes anteriores preservados'],
           ['Ainda não executado','Treino SVM completo da nova grade; rounds; seleção/vídeos'],
           ['Ainda necessário','Revisão de negativos difíceis; definir etapa e numeração experimental']])
    text('Arquitetura: algoritmos/hibridos/blobs_recuperacao.py; treino, seleção e preparação em scripts/hibridos; gerador deste PDF em scripts/analise. Plano e verificações em analise. Versões de código arquivadas nas pastas de histórico de algoritmos e scripts.')
    text('Fontes: <link href="https://scikit-image.org/docs/stable/api/skimage.feature.html">scikit-image: detecção de blobs</link>; <link href="https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html">scikit-learn: validação aninhada</link>; <link href="https://www.cs.princeton.edu/courses/archive/fall13/cos429/papers/Felzenszwalb10.pdf">Felzenszwalb et al.: mineração de negativos para SVM</link>. As técnicas não garantem ganho nesta base.')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(40,20,f'Blobs | correção técnica | página {doc.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target


if __name__=='__main__':print(report())
