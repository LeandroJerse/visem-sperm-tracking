"""Render the nested recovery-cut round using saved metrics only."""
from io import BytesIO
from pathlib import Path
import json
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors


def report(directory):
    directory=Path(directory);d=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,9)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,10)])
    def figure(fig,height):
        b=BytesIO();FigureCanvasAgg(fig);fig.savefig(b,format='png',dpi=150,bbox_inches='tight');b.seek(0);buffers.append(b);story.extend([Image(b,width=730,height=height),Spacer(1,10)])
    def bars(rows):
        fig=Figure(figsize=(10,2.4));ax=fig.subplots();bar=ax.bar([r['id'] for r in rows],[r['aggregate']['por_grupo']['individuos']['f1'] for r in rows],color='#147d92');ax.bar_label(bar,fmt='%.3f');ax.set(ylim=(0,1),ylabel='F1 indivíduos');figure(fig,170)
    def metrics(rows):
        body=[]
        for r in rows:
            m=r['aggregate']['por_grupo']['individuos'];s=r['aggregate']['cobertura_por_classe']['2']
            body.append([r['id'],*[f'{m[k]:.4f}' for k in ('precisao','recall','f1')],*[m[k] for k in ('tp','fp','fn')],f"{s['localizadas']}/{s['anotacoes']}"])
        table([['Condição','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+body)
    internal=[{'id':r['id'],**r['summary']} for r in d['internal']]
    text('Blobs híbrido | round2 | cortes de recuperação','Title')
    text('Nove condições fixas: controle sem recuperação (r2c01); recuperação margem6 sem mineração (r2c02-05) e com16 negativos humanos (r2c06-09), em cortes0/1,5/3/6. Corte da base1,5; HOG, SVM linear C=1, propostas e demais parâmetros preservados.')
    bars(internal);metrics(internal)
    text('Estas métricas são LOGO de seleção nos133 quadros de nove participantes, não a avaliação externa da regra aninhada. Escolha interna: <b>'+d['decision']['selected']+'</b>. Critério: F1 maior que controle sem perda de recall total/pequenos; empate não resolvido mantém controle. Sem promoção automática.')
    story.append(PageBreak());text('Curvas: cortes, falsos alarmes e perdas','Title')
    fig=Figure(figsize=(11,3.5));axes=fig.subplots(1,3)
    for regime,label,color in [('recovery','Sem mineração','#147d92'),('mined','Com mineração','#b85a23')]:
        rows=[(c,next(r for r in internal if r['id']==c['id'])) for c in d['conditions'] if c['regime']==regime]
        cuts=[c['config']['recovery_threshold'] for c,r in rows]
        for ax,key in zip(axes,['f1','recall','small']):
            values=[r['aggregate']['cobertura_por_classe']['2']['recall'] if key=='small' else r['aggregate']['por_grupo']['individuos'][key] for c,r in rows]
            ax.plot(cuts,values,'o-',label=label,color=color);ax.set(ylim=(0,1),xlabel='Corte da recuperação',ylabel={'f1':'F1 indivíduos','recall':'Recall indivíduos (2965)','small':'Recall pequenos (93)'}[key]);ax.grid(alpha=.2)
    axes[0].legend(fontsize=8);fig.tight_layout();figure(fig,260)
    text('Cortes maiores exigem margem SVM maior para aceitar a proposta escura. Margem não é probabilidade. As curvas compartilham ajustes idênticos por regime/divisão: somente o corte muda. Não confundir essas curvas de seleção com uma avaliação sem viés.')
    metrics([{'id':'Regra aninhada',**d['nested']}])
    text('A linha acima avalia a regra completa: em cada fold externo, escolha feita por LOGO apenas dos oito participantes restantes. A escolha final é realizada separadamente usando os nove. A exposição histórica e a seleção prévia dos recortes humanos permanecem limitações.')
    story.append(PageBreak());text('Painel externo: escolha e controles','Title')
    text('45 quadros dos participantes12/30/47, historicamente observados. Avaliados somente após escolha interna: controle, recuperação corte0 sem/com mineração e escolha se diferente. Cinco clássicos reutilizados do round0 como referências; não houve escolha com o painel externo.')
    rows=d['external']+d['classics'];bars(rows);metrics(rows)
    story.append(PageBreak());text('Variação por participante e classificação','Title')
    table([['Participante excluído','Condição escolhida internamente']]+[[r['held_out'],r['selected']] for r in d['fold_choices']])
    selected=next(r for r in d['external'] if r['id']==d['decision']['selected'])
    table([['Escolha externa','Participante','F1','TP','FP','FN','Pequenos']]+[[selected['id'],g,f"{s['por_grupo']['individuos']['f1']:.4f}",*[s['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],f"{s['cobertura_por_classe']['2']['localizadas']}/{s['cobertura_por_classe']['2']['anotacoes']}"] for g,s in selected['by_video'].items()])
    table([['Condição externa','F1 aglomerados','Acurácia condicional0/2']]+[[r['id'],str(r['aggregate']['por_grupo']['aglomerados']['f1']),str(r['aggregate']['classificacao_individuos']['acuracia_condicional'])] for r in d['external']])
    text('Indivíduos = classes0/2; aglomerados1 separados. IoU >=0,50 e pareamento exclusivo. Somar TP/FP/FN antes das métricas. Acurácia condicional considera apenas indivíduos pareados, excluindo perdas e falsos positivos.')
    story.append(PageBreak());text('Proveniência, verificação e limites','Title')
    text(f"Executados {d['fits']} ajustes reais de pipeline. O seletor registra {d['logical_fits']} ajustes lógicos antes do reaproveitamento entre cortes. Cada pipeline pode conter dois classificadores. Modelos completos reutilizados, com hashes, em novas cópias com o corte escolhido; nenhum novo treinamento completo.")
    text('Caches conferidos por recomputação das propostas, atributos, rótulos e decisões humanas em266 registros. Três controles OOF e externos reproduzidos. Predições OOF de nove condições e da regra aninhada salvas e reavaliadas. Modelos externos recarregados reproduzem as mesmas saídas. Fontes, dados e entradas preservados por hashes.')
    text('Mineração usa somente negativos dos participantes presentes em cada treino. Os16 negativos vieram do primeiro quadro de oito participantes. Dois possíveis indivíduos permanecem excluídos dos negativos. Como os recortes foram selecionados por modelo ajustado em todo o treino, esta é uma análise exploratória mesmo com seleção de corte aninhada.')
    text('O controle continua sendo referência, não um resultado novo a cada round. Nenhuma promoção, exclusão de dados, novo lote humano ou vídeo final nesta etapa. Não foi medido desempenho temporal isolado nem calculada significância estatística.')
    text('Reprodução: plano.json, selecao_interna.json, predicoes_oof_*.json, predicoes_aninhadas.json, resumo.json, verificacao.json e modelos_origem.json. Fontes em históricos de algoritmos/scripts; modelos em algoritmos/hibridos/modelos/blobs/round2. PDF regenerável dos resultados salvos.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f'blobs | round2 | seleção de cortes | página {doc.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
