"""Comparable PDF for training-driven threshold hybrid rounds."""
import json
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape


def generate(directory):
    directory=Path(directory)
    data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'))
    plan=json.loads((directory/'plano.json').read_text(encoding='utf-8'))
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):
        story.extend([Paragraph(value,styles[style]),Spacer(1,8)])
    def table(values):
        t=Table(values,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,8)])
    def graph(fig,height=165):
        buf=BytesIO();FigureCanvasAgg(fig);fig.savefig(buf,format='png',dpi=135,bbox_inches='tight');buf.seek(0);buffers.append(buf)
        story.extend([Image(buf,width=740,height=height),Spacer(1,8)])
    def metric(row):return row['aggregate']['por_grupo']['individuos']
    def num(v):return 'Sem casos' if v is None else f'{v:.4f}'
    round_name=plan['round'];winner=data['selected'];trials=data['candidates']
    text(f'Limiarização + SVM - {round_name}','Title')
    text(escape(plan['hypothesis']))
    text('Seleção: 133 quadros de nove participantes, predições fora do fold (OOF). Indivíduos 0/2, IoU >= 0,50, pareamento exclusivo; F1 calculado pela soma de TP/FP/FN. A primeira configuração é o controle anterior; empates preservam o controle.')
    fig=Figure(figsize=(11,3));ax=fig.subplots();values=[metric(r['oof'])['f1'] for r in trials]
    bars=ax.bar([r['id'] for r in trials],values,color=['#147d92' if r['id']==winner['id'] else '#8b9aa7' for r in trials]);ax.bar_label(bars,fmt='%.4f',padding=3)
    ax.set(ylim=(0,1),ylabel='F1 de indivíduos',title='Todas as configurações: F1 no treino OOF');graph(fig)
    table([['Configuração','Precisão','Recall','F1','TP','FP','FN','Pequenos']]+[[r['id'],*[num(metric(r['oof'])[k]) for k in ('precisao','recall','f1')],*[str(metric(r['oof'])[k]) for k in ('tp','fp','fn')],f"{r['oof']['aggregate']['cobertura_por_classe']['2']['localizadas']}/{r['oof']['aggregate']['cobertura_por_classe']['2']['anotacoes']}"] for r in trials])
    text(f"Escolha interna: <b>{winner['id']}</b>. Maior F1 OOF; não significa aceitação final pelo pesquisador. A busca adaptativa sobre os mesmos folds torna esses valores otimistas para estimar generalização.")
    story.append(PageBreak());text('Comparação exploratória externa','Title')
    text('Mesmos 45 quadros dos participantes 12, 30 e 47: 633 ocorrências individuais, 41 pequenas. Dados já observados; não é teste inédito. Clássicos e round0 são controles salvos com hashes verificados. O painel não decide configurações das próximas rodadas.')
    comparisons=data['comparisons'];labels=[r['id'] for r in comparisons]
    fig=Figure(figsize=(11,3));a,b=fig.subplots(1,2);x=np.arange(len(comparisons))
    bars=a.bar(x,[metric(r)['f1'] for r in comparisons],color='#147d92');a.bar_label(bars,fmt='%.3f',fontsize=8,padding=3)
    a.set(xticks=x,xticklabels=labels,ylim=(0,1),title='F1 de indivíduos',ylabel='F1');a.tick_params(axis='x',labelsize=8)
    b.bar(x-.18,[metric(r)['precisao'] for r in comparisons],.36,label='Precisão');b.bar(x+.18,[metric(r)['recall'] for r in comparisons],.36,label='Recall');b.set(xticks=x,xticklabels=labels,ylim=(0,1),title='Precisão e recall');b.tick_params(axis='x',labelsize=8);b.legend(fontsize=8);fig.tight_layout();graph(fig)
    table([['Modelo','Precisão','Recall','F1','TP','FP','FN']]+[[r['id'],*[num(metric(r)[k]) for k in ('precisao','recall','f1')],*[str(metric(r)[k]) for k in ('tp','fp','fn')]] for r in comparisons])
    text('Os controles clássicos s099 e s101 empatam em F1. O maior clássico é referência descritiva; não foi selecionado novamente para teste final. Nenhuma inferência de significância é feita com apenas três participantes.')
    story.append(PageBreak());text('Pequenos, participantes e configurações','Title')
    current=data['external'];prior=data['previous_external'];groups=list(current['by_video'])
    table([['Participante','F1 anterior','F1 atual','TP atual','FP atual','FN atual']]+[[v,num(metric(prior['by_video'][v] if 'aggregate' in prior['by_video'][v] else {'aggregate':prior['by_video'][v]})['f1']),num(current['by_video'][v]['por_grupo']['individuos']['f1']),*[str(current['by_video'][v]['por_grupo']['individuos'][k]) for k in ('tp','fp','fn')]] for v in groups])
    coverage=current['aggregate']['cobertura_por_classe'];classification=current['aggregate']['classificacao_individuos']
    text('Cobertura final: '+ '; '.join(f"classe {k}: {coverage[k]['localizadas']}/{coverage[k]['anotacoes']}" for k in ('0','2'))+f". F1 aglomerados: {num(current['aggregate']['por_grupo']['aglomerados']['f1'])}. Acurácia 0/2 condicionada aos pares: {num(classification['acuracia_condicional'])}.")
    table([['ID','Limiar','Margem','Área mín.','Fechamento','Atributos','Kernel','C','Corte']]+[
        [item['id'],item['config'].get('method','otsu'),str(item['config'].get('margin',3)),
         str(item['config'].get('min_area',12)),str(item['config'].get('closing',3)),
         item['options']['features'],item['options']['kernel'],str(item['options']['C']),str(item['threshold'])]
        for item in plan['candidates']])
    text('Margem e fechamento em pixels; área mínima em pixels quadrados. HOG inclui atributos compactos e gradientes; compact usa 20 atributos. Corte é margem de decisão SVM, não probabilidade. Demais parâmetros e origens estão em plano.json.')
    text('Suporte no ajuste final (propostas, não indivíduos únicos): '+escape(json.dumps(data['training_counts']))+'.')
    text(f"Tempo de inferência atual: {data['seconds']/45:.4f} s/quadro; inclui propostas, atributos e SVM, exclui I/O. Uma medição local, sem garantia de benchmark isolado.")
    story.append(PageBreak());text('Método, perdas e verificação','Title')
    text('Duas SVMs: aceitação/fundo e classificação 0/1/2. StandardScaler ajustado apenas no treino de cada fold; pesos balanceados. Folds fixos: {11,23,36} e {15,19,21,22,35,60}. Propostas ambíguas excluídas; negativos homogêneos afastados das anotações. Margem SVM não é probabilidade.')
    text('Contraste com a rodada anterior: '+escape(data['interpretation']))
    text('Cobertura intermediária das propostas no treino, sem pareamento exclusivo: '+escape(json.dumps(winner['coverage'],ensure_ascii=False))+'. Não equivale a recall final. A SVM não recupera um indivíduo que não gerou caixa adequada.')
    text('O painel externo é apenas descritivo. Alterações de round1/2 isolam geometria/segmentação; round3 cruza atributos/kernel; round4 altera somente corte. Round5 não escolhe novos parâmetros: testa reprodução do ajuste congelado.')
    text('Modelo e metadados: '+escape(data['model'])+'. Código permanece em algoritmos/hibridos; executor em scripts/hibridos; relatório e avaliadores em analise. Configurações e resultados estão separados por round e batch.')
    text('Conferências automáticas: caixas serializadas reavaliadas; modelo recarregado e predições reproduzidas nos 45 quadros; hashes de originais e fontes verificados. A conferência visual deste PDF é registrada separadamente no fechamento.')
    text('Limitações: dados e folds reutilizados; poucos participantes; negativos não equivalem a fundo biologicamente certificado; poucos positivos pequenos. Melhora no treino ou neste painel não comprova superioridade geral.')
    text('Rastreabilidade: plano.json, resumo.json, selecao_interna.json, predicoes_oof.json, predicoes_SVM.json, verificacao.json e execucao.json. O relatório pode ser regenerado dessas saídas sem treinamento.')
    def footer(c,d):c.setFont('Helvetica',8);c.drawString(40,20,f'limiarizacao_hibrido | {round_name} | página {d.page}')
    target=directory/'relatorio.pdf'
    if target.exists():raise FileExistsError(target)
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
