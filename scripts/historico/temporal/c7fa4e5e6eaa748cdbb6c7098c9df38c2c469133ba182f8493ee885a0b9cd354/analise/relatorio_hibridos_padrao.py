"""One report contract for the three independent hybrid families."""
from pathlib import Path
import json
import math
from io import BytesIO
from xml.sax.saxutils import escape
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,landscape


def metrics(counts):
    if not all(k in counts and type(counts[k]) is int and counts[k]>=0 for k in ('tp','fp','fn')):
        raise ValueError('detection TP/FP/FN required')
    tp,fp,fn=(counts[k] for k in ('tp','fp','fn'))
    return {'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
            'precisao':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None}


def validate(data):
    if data.get('family') not in ('limiarizacao','blobs','watershed'):
        raise ValueError('unknown family')
    if data.get('verified') and data.get('evidence')!='recomputed':
        raise ValueError('documented values cannot be called verified')
    for row in data.get('results',[]):
        counts=row['aggregate']['por_grupo']['individuos']
        for key,value in metrics(counts).items():
            if value is None:
                if counts[key] is not None:raise ValueError('undefined metric replaced')
            elif not math.isclose(value,counts[key],abs_tol=1e-12):
                raise ValueError('metric differs from counts')


def generate_report(directory):
    directory=Path(directory)
    data=json.loads((directory/'resumo.json').read_text(encoding='utf-8'));validate(data)
    rows=data['results'];family=data['family'];styles=getSampleStyleSheet();story=[];buffers=[]
    labels=[r['id'] for r in rows]
    def text(s,style='BodyText'):
        story.extend([Paragraph(s,styles[style]),Spacer(1,8)])
    def table(values):
        t=Table(values,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#163449')),
          ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
          ('FONTSIZE',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
          ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#edf2f5'),colors.white])]))
        story.extend([t,Spacer(1,10)])
    def graph(fig,height=225):
        buf=BytesIO();FigureCanvasAgg(fig);fig.savefig(buf,format='png',dpi=130,bbox_inches='tight');buf.seek(0)
        buffers.append(buf);story.append(Image(buf,width=740,height=height))
    def m(r):return r['aggregate']['por_grupo']['individuos']
    def num(x):return 'Sem casos' if x is None else f'{x:.4f}'
    text(f"{family.capitalize()} + SVM — {data['round']}",'Title')
    text('Comparação real de detecção • indivíduos 0/2 • IoU ≥ 0,50 • pareamento exclusivo')
    text('Reconstrução em 05/10/2026. 133 quadros de treino de nove participantes; painel exploratório de 45 quadros de 12, 30 e 47. Dados conhecidos: não é teste inédito. Referências clássicas e híbrido usam exatamente as mesmas imagens e avaliador.')
    fig=Figure(figsize=(11,3));ax=fig.subplots()
    values=[m(r)['f1'] for r in rows]
    bars=ax.bar(labels,[np.nan if v is None else v for v in values],color=['#147d92' if r['kind']=='hybrid' else '#8b9aa7' for r in rows])
    ax.bar_label(bars,labels=[num(v) for v in values],padding=3,fontsize=9)
    ax.set(ylim=(0,1.05),ylabel='F1 de indivíduos',title='F1: clássicos e híbrido da mesma família');ax.grid(axis='y',alpha=.2)
    graph(fig)
    table([['Configuração','Precisão','Recall','F1','TP','FP','FN']]+[[r['id'],*[num(m(r)[k]) for k in ('precisao','recall','f1')],*[str(m(r)[k]) for k in ('tp','fp','fn')]] for r in rows])
    story.append(PageBreak());text('Cobertura, classificação e participantes','Title')
    videos=list(rows[0]['by_video']);fig=Figure(figsize=(11,3));a,b=fig.subplots(1,2)
    x=np.arange(len(rows))
    a.bar(x-.18,[m(r)['precisao'] if m(r)['precisao'] is not None else np.nan for r in rows],.36,label='Precisão')
    a.bar(x+.18,[m(r)['recall'] if m(r)['recall'] is not None else np.nan for r in rows],.36,label='Recall')
    a.set(xticks=x,xticklabels=labels,ylim=(0,1.05),title='Precisão e recall');a.legend(fontsize=8)
    matrix=np.array([[r['by_video'][v]['por_grupo']['individuos']['f1'] if r['by_video'][v]['por_grupo']['individuos']['f1'] is not None else np.nan for v in videos] for r in rows])
    b.imshow(matrix,vmin=0,vmax=1,aspect='auto',cmap='Blues');b.set(xticks=range(len(videos)),xticklabels=videos,yticks=x,yticklabels=labels,title='F1 por participante')
    for i in range(len(rows)):
        for j in range(len(videos)):b.text(j,i,num(None if np.isnan(matrix[i,j]) else matrix[i,j]),ha='center',va='center',fontsize=8,color='white' if matrix[i,j]>.6 else 'black')
    fig.tight_layout();graph(fig)
    table([['Configuração','Normais localizados','Pequenos localizados','F1 aglomerados','Acurácia 0/2 nos pares']]+[[r['id'],*[f"{r['aggregate']['cobertura_por_classe'][k]['localizadas']}/{r['aggregate']['cobertura_por_classe'][k]['anotacoes']}" for k in ('0','2')],num(r['aggregate']['por_grupo']['aglomerados']['f1']),num(r['aggregate']['classificacao_individuos']['acuracia_condicional'])] for r in rows])
    text('Os denominadores são ocorrências anotadas em quadros, não indivíduos únicos. Trocas 0/2 contam como detecção correta e classificação incorreta. Quadros do mesmo participante são correlacionados; melhora agregada não comprova generalização.')
    story.append(PageBreak());text('Treinamento, custo e conclusão','Title')
    text('Duas SVMs: uma aceita/rejeita propostas; outra classifica as aceitas em normal, aglomerado ou pequeno. Neste round0: 20 atributos compactos, StandardScaler dentro de cada fold, kernel linear, pesos balanceados; C em {0,1; 1; 10} e cortes de aceitação em {−0,5; 0; 0,5; 1}. Escolha pelo F1 de detecção fora do fold no treino; refit nos nove participantes. O painel externo não seleciona parâmetros.')
    text('Folds de participantes: {11,23,36} e {15,19,21,22,35,60}. Propostas ambíguas são excluídas do treino; negativos limitados a regiões homogêneas afastadas das anotações. A classe 3 significa fundo de treino, não uma nova classe biológica. Limitações: anotações incompletas e poucas propostas positivas de pequenos.')
    text('Modelo escolhido: '+escape(json.dumps(data['training']['options'],ensure_ascii=False))+f"; corte={data['training']['threshold']}; F1 OOF={data['training']['oof_f1']:.4f}.")
    text('Suporte no refit (candidatos, não objetos únicos): '+escape(json.dumps(data['training']['counts'],ensure_ascii=False))+'. Classes ausentes: '+str(data['training']['missing_classes'])+'.')
    hybrid=next(r for r in rows if r['kind']=='hybrid');best=max((r for r in rows if r['kind']=='classic'),key=lambda r:m(r)['f1'])
    delta=m(hybrid)['f1']-m(best)['f1']
    text(f"<b>Comparação descritiva:</b> híbrido F1={m(hybrid)['f1']:.4f}; melhor clássico observado ({best['id']}) F1={m(best)['f1']:.4f}; diferença={100*delta:+.2f} pontos percentuais. O máximo clássico é uma referência descritiva neste painel, não uma nova seleção de finalistas.")
    table([['Configuração','Tempo médio por quadro (s)']]+[[r['id'],f"{r['seconds']/45:.4f}"] for r in rows])
    text('Tempo do híbrido inclui propostas, atributos e inferência; leitura/gravação e treinamento ficam fora. Medida de uma execução, com possível concorrência entre processos: não é benchmark isolado. Diagnósticos de propostas não substituem este F1.')
    text('Rastreabilidade: plano.json, execucao.json, resumo.json, predicoes por configuração e procedencia.json neste batch. Código em algoritmos/hibridos; modelos em algoritmos/hibridos/modelos. Nenhum código-fonte foi copiado para resultados. Round0 é referência reconstruída; rounds1–5 apagados não foram declarados recuperados.')
    def footer(c,d):c.setFont('Helvetica',8);c.drawString(40,20,f"{family} | {data['round']} | página {d.page}")
    path=directory/'relatorio.pdf'
    SimpleDocTemplate(str(path),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return path
