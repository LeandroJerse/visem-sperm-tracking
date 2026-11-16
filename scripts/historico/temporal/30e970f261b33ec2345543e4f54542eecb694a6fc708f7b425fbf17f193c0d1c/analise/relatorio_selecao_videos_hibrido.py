"""Selection and full-video reports from saved detection aggregates."""
import json
from io import BytesIO
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def report(directory):
    directory=Path(directory);data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    rows=sorted(data['results'],key=lambda r:-r['aggregate']['por_grupo']['individuos']['f1'])
    story=[];styles=getSampleStyleSheet();buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,8)])
    def table(values):
        t=Table(values,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,8)])
    def num(v):return 'Sem casos' if v is None else f'{v:.4f}'
    def metrics(row):return row['aggregate']['por_grupo']['individuos']
    text('Limiarização híbrida - '+data['stage'],'Title')
    text(data['description'])
    text('F1 de indivíduos (classes 0/2), IoU >= 0,50 e pareamento exclusivo. TP/FP/FN somados antes das métricas. Aglomerados e classificação 0/2 são apresentados separadamente. Quadros vizinhos são dependentes; não são indivíduos únicos.')
    fig=Figure(figsize=(11,3));ax=fig.subplots();values=[metrics(r)['f1'] for r in rows];bars=ax.bar([r['id'] for r in rows],values,color='#147d92')
    if len(rows)<=10:ax.bar_label(bars,fmt='%.4f',padding=3)
    ax.set(ylim=(0,1),ylabel='F1 indivíduos',title='Comparação nas mesmas entradas');ax.tick_params(axis='x',labelsize=7,rotation=45 if len(rows)>10 else 0)
    buf=BytesIO();FigureCanvasAgg(fig);fig.savefig(buf,format='png',dpi=140,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.extend([Image(buf,width=740,height=215),Spacer(1,10)])
    text('Escolhas congeladas para os vídeos: '+', '.join(data['selected'])+'. No conjunto final, o ranking é descritivo e não altera parâmetros. Dados historicamente expostos: não é teste inédito.')
    for start in range(0,len(rows),14):
        story.append(PageBreak());text('Métricas por configuração','Title')
        table([['ID','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],*[num(metrics(r)[k]) for k in ('precisao','recall','f1')],*[str(metrics(r)[k]) for k in ('tp','fp','fn')],f"{r['aggregate']['cobertura_por_classe']['2']['localizadas']}/{r['aggregate']['cobertura_por_classe']['2']['anotacoes']}"] for r in rows[start:start+14]])
        text('Pequenos: ocorrências localizadas / anotadas. F1 alto não assegura bom recall ou cobertura de pequenos. IDs e parâmetros completos constam em plano.json; modelos ficam em algoritmos/hibridos/modelos/limiarizacao/selecao.')
    story.append(PageBreak());text('Variação por vídeo e classificação','Title')
    chosen=[r for r in rows if r['id'] in data['selected']];videos=sorted(chosen[0]['by_video'])
    table([['ID',*[f'F1 vídeo {v}' for v in videos],'F1 aglomerados','Acurácia 0/2']]+[[r['id'],*[num(r['by_video'][v]['por_grupo']['individuos']['f1']) for v in videos],num(r['aggregate']['por_grupo']['aglomerados']['f1']),num(r['aggregate']['classificacao_individuos']['acuracia_condicional'])] for r in chosen])
    text('Acurácia 0/2 considera somente pares localizados; exclui FN e FP. Ausência de anotação não comprova ausência de objeto. O relatório não certifica completude biológica das anotações.')
    text('Treino: mesmos 133 quadros de nove participantes usados nos rounds. Todas as configurações candidatas foram fixadas antes da seleção. Normalizadores e SVMs foram ajustados apenas no treino. Nenhuma mineração ou ajuste de limiar usou vídeos de seleção/finais.')
    text('Vídeos completos: anotação à esquerda, detecção à direita; legenda de classes e TP/FP/FN por quadro. MP4 H.264, yuv420p, FPS original. Galeria assistir.html na pasta de cada etapa. Cada exportação é decodificada integralmente e conferida quanto a dimensões, FPS e quantidade de quadros.')
    text('Rastreabilidade: plano.json, modelos com hashes, predições JSONL por configuração/quadro, resumo.json e verificacao.json. Conferência temporal reaproveita o método dos clássicos: cinco referências JPEG, comparação MAE contra todos os quadros, mínimo único no índice previsto.')
    text('A classificação das cinco candidatas foi definida na seleção em imagens. Vídeos de seleção verificam comportamento temporal, sem retreino; as mesmas cinco seguem para avaliação final. Empate exato no limite das cinco interrompe a promoção automática.')
    def footer(c,d):c.setFont('Helvetica',8);c.drawString(40,20,f"limiarizacao_hibrido | {data['stage']} | página {d.page}")
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=30,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
