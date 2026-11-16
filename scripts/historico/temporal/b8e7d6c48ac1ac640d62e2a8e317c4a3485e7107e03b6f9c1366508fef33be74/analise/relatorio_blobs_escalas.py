"""Regenerable, graphical reports for the separate scales/LOGO blobs cycle."""
import json
from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors


def report(directory):
    directory=Path(directory);data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'));plan=json.loads((directory/'plano.json').read_text(encoding='utf-8'))
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(value,styles[style]),Spacer(1,7)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,8)])
    def graph(fig,height=170):
        buf=BytesIO();FigureCanvasAgg(fig);fig.savefig(buf,format='png',dpi=145,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.extend([Image(buf,width=740,height=height),Spacer(1,8)])
    def metrics(row):return row['aggregate']['por_grupo']['individuos']
    def num(value):return 'Sem casos' if value is None else f'{value:.4f}'
    def small(row):
        c=row['aggregate']['cobertura_por_classe']['2'];return f"{c['localizadas']}/{c['anotacoes']}"
    winner=data['selected'];trials=data['candidates'];name=plan['round']
    text('Blobs híbrido - '+name+' | novo ciclo escalas/LOGO','Title')
    text(escape(plan['hypothesis']))
    text('Treino: 133 quadros, nove participantes. Um participante fora por fold (9 folds). F1 de indivíduos 0/2, IoU >= 0,50, pareamento exclusivo; TP/FP/FN somados antes das métricas. Folds reutilizados na busca: seleção exploratória, não CV aninhada.')
    fig=Figure(figsize=(11,2.5));ax=fig.subplots();bars=ax.bar([r['id'] for r in trials],[metrics(r['oof'])['f1'] for r in trials],color=['#147d92' if r['id']==winner['id'] else '#99a9b4' for r in trials]);ax.bar_label(bars,fmt='%.4f',padding=3);ax.set(ylim=(0,1),ylabel='F1 indivíduos',title='Predições fora do fold: todas as condições');ax.tick_params(axis='x',labelsize=6 if len(trials)>12 else 9,rotation=45 if len(trials)>12 else 0);graph(fig,140)
    table([['ID','Gerador','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],r['config']['backend'],*[num(metrics(r['oof'])[k]) for k in ('precisao','recall','f1')],*[str(metrics(r['oof'])[k]) for k in ('tp','fp','fn')],small(r['oof'])] for r in trials])
    text(f"Escolha para continuar a pesquisa: <b>{winner['id']}</b>. Empates retêm o controle. Escolha interna não equivale a substituição do algoritmo anterior.")
    story.append(PageBreak());text('Comparação externa nas mesmas imagens','Title')
    text('Painel exploratório: 45 quadros dos participantes 12, 30 e 47. Dados historicamente observados; não usados para escolher as próximas condições. Controles clássicos recalculados; antigo s004 preservado e inferido com seu modelo congelado.')
    rows=data['controls']['external']+[{'id':'novo',**data['external']}]
    if data['previous_external']:rows.append({'id':'novo anterior',**data['previous_external']})
    fig=Figure(figsize=(11,2.8));ax=fig.subplots();bars=ax.bar([r['id'] for r in rows],[metrics(r)['f1'] for r in rows],color='#147d92');ax.bar_label(bars,fmt='%.3f',padding=3);ax.set(ylim=(0,1),ylabel='F1 indivíduos');graph(fig,160)
    table([['Controle','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],*[num(metrics(r)[k]) for k in ('precisao','recall','f1')],*[str(metrics(r)[k]) for k in ('tp','fp','fn')],small(r)] for r in rows])
    text('Critério aprovado para substituir: F1 maior, sem redução de recall total nem de pequenos frente aos controles. Elegível neste treino e painel: <b>'+('SIM' if data['replace_eligible_on_current_panels'] else 'NÃO')+'</b>. Mesmo um resultado elegível aqui não conclui a avaliação em vídeos, que não foi executada neste ciclo.')
    story.append(PageBreak());text('Variação por participante e pequenos','Title')
    fig=Figure(figsize=(11,2.8));a,b=fig.subplots(1,2);videos=list(data['external']['by_video']);x=np.arange(len(videos))
    old=data['controls']['external'][0]
    a.bar(x-.18,[old['by_video'][v]['por_grupo']['individuos']['f1'] for v in videos],.36,label='antigo s004');a.bar(x+.18,[data['external']['by_video'][v]['por_grupo']['individuos']['f1'] for v in videos],.36,label='novo');a.set(xticks=x,xticklabels=videos,ylim=(0,1),title='F1 por participante externo');a.legend(fontsize=8)
    labels=['antigo','novo'];b.bar(labels,[old['aggregate']['cobertura_por_classe']['2']['recall'],data['external']['aggregate']['cobertura_por_classe']['2']['recall']],color=['#99a9b4','#147d92']);b.set(ylim=(0,1),title='Recall dos pequenos: painel externo',ylabel='Localizados / anotados');fig.tight_layout();graph(fig,165)
    table([['Participante','F1','TP','FP','FN','Pequenos']]+[[v,num(data['external']['by_video'][v]['por_grupo']['individuos']['f1']),*[str(data['external']['by_video'][v]['por_grupo']['individuos'][k]) for k in ('tp','fp','fn')],f"{data['external']['by_video'][v]['cobertura_por_classe']['2']['localizadas']}/{data['external']['by_video'][v]['cobertura_por_classe']['2']['anotacoes']}"] for v in videos])
    agg=data['external']['aggregate'];text('Aglomerados F1: '+num(agg['por_grupo']['aglomerados']['f1'])+'; acurácia de classificação 0/2 condicionada aos pares: '+num(agg['classificacao_individuos']['acuracia_condicional'])+'. Essa acurácia exclui FP e FN.')
    table([['Treino: suporte do ajuste final','Normal (0)','Aglomerado (1)','Pequeno (2)','Fundo relativo (3)'],['Propostas, não indivíduos únicos',*[str(data['training_counts'][str(k)]) for k in (0,1,2,3)]]])
    text('Suporte de classes e fallback de classificação constam por fold em selecao_interna.json. Uma classe positiva única usa DummyClassifier; não é SVM multiclasses. Não assumir que ausência de anotação significa fundo biológico.')
    story.append(PageBreak());text('Onde os indivíduos se perdem','Title')
    trace=winner['trace'];stages=['unlimited','proposal','acceptance','classification','nms'];labels=['Sem limite','Após limite','Aceitação','Classe 0/2','Após NMS']
    fig=Figure(figsize=(11,2.8));a,b=fig.subplots(1,2)
    for ax,classes,title in [(a,('0','2'),'Indivíduos: cobertura intermediária OOF'),(b,('2',),'Pequenos: cobertura intermediária OOF')]:
        total=sum(trace['annotations'][k] for k in classes);values=[sum(trace[stage][k] for k in classes)/total if total else 0 for stage in stages];bars=ax.bar(labels,values,color='#147d92');ax.bar_label(bars,fmt='%.3f',padding=3,fontsize=8);ax.set(ylim=(0,1),title=title,ylabel='Cobertos / anotados');ax.tick_params(axis='x',rotation=15,labelsize=8)
    fig.tight_layout();graph(fig,180)
    text('Cobertura intermediária: existe alguma caixa com IoU >= 0,50; não usa pareamento exclusivo e NÃO é recall/F1 final. O corte de 192 propostas é orçamento computacional deste experimento; não é regra biológica. A ordenação depende só do contraste local na imagem.')
    text(f"Geradas no treino: {trace['generated']}; descartadas pelo limite: {trace['capped']}; propostas processadas: {trace['candidates']}. Anotações pequenas com centro de proposta dentro da caixa anotada: {trace['center_inside']['2']}/{trace['annotations']['2']}. Proposta centrada ainda pode ter tamanho inadequado para IoU.")
    text(f"Custo observado no treino: {winner['extraction_seconds']/133:.4f} s/quadro para propostas, atributos e rotulagem de treino. Inferência externa: {data['seconds']/45:.4f} s/quadro. Medições locais únicas; não são benchmark isolado. A extração de treino não é latência de inferência.")
    text('Substituição frente a cada controle no painel: '+escape(json.dumps(data['eligibility']['external'],ensure_ascii=False))+'. O desempenho dos vídeos finais do ciclo anterior não foi consumido pela seleção deste ciclo.')
    story.append(PageBreak());text('Configurações, exemplos e reprodução','Title')
    table([['ID','Gerador','Escala','Margem','Polaridade','Pré-proc.','Resposta/Rep.','Atributos','Kernel','C','Corte']]+[[r['id'],r['config']['backend'],str(r['config']['scale']),str(r['config']['margin']),r['config']['polarity'],r['config']['preprocess'],str(r['config']['repeatability'] if r['config']['backend']=='simpleblob' else r['config']['response']),r['options']['features'],r['options']['kernel'],str(r['options']['C']),str(r['threshold'])] for r in trials])
    images=sorted(directory.glob('exemplo_*.jpg'))
    if images:story.append(Table([[Image(str(p),width=240,height=110) for p in images]],hAlign='LEFT'));story.append(Spacer(1,8))
    text('Exemplos: anotação à esquerda e predição à direita. As imagens originais e anotações foram preservadas. Visualizações individuais em exemplo_*.jpg permitem ampliar as caixas.')
    text('Modelo: '+escape(data['model'])+'. Pipeline candidato em algoritmos/hibridos/blobs_escalas.py; família blobs independente. Executores em scripts/hibridos; avaliadores e PDFs em scripts/analise. Arquivos do ciclo anterior intactos.')
    text('Verificações: predições serializadas reavaliadas, modelos recarregados com reprodução em 45 quadros, grupos de treino/validação disjuntos e hashes de originais/código. Round5 exige igualdade exata das predições OOF e externas de round4. Conferência visual deste PDF registrada no fechamento.')
    text('Fontes e parâmetros completos: plano.json; configuração escolhida e suporte por fold: resumo.json e selecao_interna.json; rastreabilidade do ciclo: ciclo_escalas_logo.json na raiz da família. F1 maior isoladamente não permite excluir o controle antigo.')
    def footer(c,d):c.setFont('Helvetica',8);c.drawString(40,20,f'blobs | escalas_logo | {name} | página {d.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
