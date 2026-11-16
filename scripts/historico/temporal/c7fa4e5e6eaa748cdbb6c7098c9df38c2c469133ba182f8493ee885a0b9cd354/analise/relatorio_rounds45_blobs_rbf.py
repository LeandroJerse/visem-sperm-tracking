"""Comparable PDF for exploratory and nested RBF trials."""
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
    directory=Path(directory);d=json.loads((directory/'resumo.json').read_text(encoding='utf-8'));target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,9)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,10)])
    def graph(rows):
        fig=Figure(figsize=(10,2.2));FigureCanvasAgg(fig);ax=fig.subplots();bars=ax.bar([r['id'] for r in rows],[r['aggregate']['por_grupo']['individuos']['f1'] for r in rows],color='#147d92');ax.bar_label(bars,fmt='%.4f');ax.set(ylim=(0,1),ylabel='F1 indivíduos0/2')
        buf=BytesIO();fig.savefig(buf,format='png',dpi=150,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.extend([Image(buf,width=730,height=150),Spacer(1,10)])
    def metrics(rows):
        body=[]
        for r in rows:
            a=r['aggregate'];m=a['por_grupo']['individuos'];small=a['cobertura_por_classe']['2']
            body.append([r['id'],*[f'{m[k]:.4f}' for k in ('precisao','recall','f1')],*[m[k] for k in ('tp','fp','fn')],f"{small['localizadas']}/{small['anotacoes']}",a['classificacao_individuos']['pares_incorretos']])
        table([['Condição','Precisão','Recall','F1','TP','FP','FN','Pequenos','Erros0/2']]+body)
    internal=[{'id':t['id'],**t['summary']} for t in d['internal']]
    text('Blobs híbrido | '+d['round']+' | SVM RBF','Title')
    text('Base preservada, ramo de recuperação margem6. RBF C=1, gamma=scale; comparar compactos20 e HOG+compactos308, cortes0/0,5/1. Controle sem recuperação; round4 inclui controle linear/HOG corte1,5. Sem novos rótulos ou mineração.')
    graph(internal);metrics(internal)
    text('Métricas LOGO de seleção:133 quadros/nove participantes. Escolha interna: <b>'+d['decision']['selected']+'</b>. Exige F1 maior sem perda de recall total/pequenos; empate conserva controle. Troca0/2 é TP de localização e erro de classificação separado, IoU>=0,50 exclusivo.')
    story.append(PageBreak());text('Configurações e classificação0/2','Title')
    table([['ID','Estratégia','Atributos recuperação','Kernel','Corte recuperação']]+[[c['id'],c['config']['strategy'],c['options']['features'],c['options']['kernel'],c['config']['recovery_threshold']] for c in d['conditions']])
    table([['ID','0 previsto0','0 previsto2','2 previsto0','2 previsto2','Erros0/2']]+[[r['id'],*r['aggregate']['classificacao_individuos']['matriz_confusao'][0],*r['aggregate']['classificacao_individuos']['matriz_confusao'][1],r['aggregate']['classificacao_individuos']['pares_incorretos']] for r in internal])
    text('Matriz somente de indivíduos pareados. Trocas não viram FN. Acurácia condicional não inclui perdas nem falsas detecções. Normalizadores ajustados no treino de cada fold; base sempre HOG/linear C=1 corte1,5.')
    story.append(PageBreak());text('Validação e comparação externa','Title')
    if d['nested']:
        metrics([{'id':'Regra aninhada',**d['nested']}]);text('Escolhas por participante excluído: '+'; '.join(f['held_out']+': '+f['selected'] for f in d['fold_choices'])+'. A escolha de cada fold usa somente os outros oito participantes.')
    else:text('Round4 é busca exploratória por LOGO. Não confundir o maior F1 da busca com avaliação independente. O round5 confirma a grade RBF completa com seleção aninhada, sem usar o painel externo para escolher.')
    text('Painel externo:45 quadros historicamente observados. Somente controle e escolha interna avaliados. Clássicos reutilizados como referências. Não é um teste inédito.')
    rows=d['external']+d['classics'];graph(rows);metrics(rows)
    story.append(PageBreak());text('Participantes, auditoria e decisão','Title')
    chosen=next(r for r in d['external'] if r['id']==d['decision']['selected'])
    table([['Participante','F1','TP','FP','FN','Pequenos','Erros0/2']]+[[g,f"{s['por_grupo']['individuos']['f1']:.4f}",*[s['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],f"{s['cobertura_por_classe']['2']['localizadas']}/{s['cobertura_por_classe']['2']['anotacoes']}",s['classificacao_individuos']['pares_incorretos']] for g,s in chosen['by_video'].items()])
    table([['Condição externa','F1 aglomerados']]+[[r['id'],str(r['aggregate']['por_grupo']['aglomerados']['f1'])] for r in d['external']])
    text(f"{d['fits']} ajustes reais de pipeline; {d['preserved_checks']} verificações de preservação da base. Cache de escores testado contra inferência original. Predições JSON reavaliadas, controles reproduzidos, modelos recarregados conferidos. Fontes/dados por hashes; modelos anteriores preservados.")
    text('Porta para vídeos: '+('atendida' if d['advance_to_videos'] else 'não atendida nesta etapa')+'. Requer escolha superior ao controle, confirmação aninhada sem regressão de F1/recall/pequenos e checagem externa sem regressão. Não autoriza recalibrar pelo externo. Nenhuma promoção automática.')
    text('Arquivos: plano.json, resumo.json, predicoes_*.json, verificacao.json. Galeria em imagens/index.html. Modelo em algoritmos/hibridos/modelos/blobs/'+d['round']+'. Dados já expostos e escolhas anteriores continuam sendo limitações. Não foi medido benchmark temporal isolado nem significância estatística.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f"blobs | {d['round']} | RBF | página {doc.page}")
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
