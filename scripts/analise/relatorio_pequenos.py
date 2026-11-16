"""Small-individual diagnostic reports from persisted predictions only."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import hashlib
import os
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).resolve().parents[2]/'tmp/matplotlib'))
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib import colors
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest


def report_batch(batch: Path) -> dict:
    batch=Path(batch);plan=read(batch/'plano.json');data=read(batch/'resumo.json')
    trials=data['trials'];styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):
        story.extend([Paragraph(escape(str(value)),styles[style]),Spacer(1,8)])
    def table(rows):
        item=Table(rows,repeatRows=1,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#173e50')),
          ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),8),
          ('BOTTOMPADDING',(0,0),(-1,-1),6),('GRID',(0,0),(-1,-1),.3,colors.lightgrey)]))
        story.extend([item,Spacer(1,10)])
    def figure(fig,height=215):
        FigureCanvasAgg(fig);buf=BytesIO();fig.savefig(buf,format='png',dpi=130,bbox_inches='tight')
        buf.seek(0);buffers.append(buf);story.append(Image(buf,width=720,height=height))
    fmt=lambda value:'N/A' if value is None else f'{value:.4f}'
    text(f"Pequenos | {plan['family']} | {plan['variant']} | round{plan['round']}",'Title')
    text('Diagnóstico dos controles congelados, antes de alterar propostas. Nenhum modelo treinado nesta rodada.')
    text('Desenvolvimento com pesos previamente ajustados nesses participantes: NÃO OOF e NÃO generalização independente.')
    text('Métrica: indivíduos 0+2 agrupados, IoU >=0,50, pareamento exclusivo; somas de TP/FP/FN antes de F1.')
    fig=Figure(figsize=(10,3));ax=fig.subplots();bars=ax.bar([r['id'] for r in trials],[r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for r in trials],color='#198b83')
    ax.bar_label(bars,fmt='%.4f',padding=3);ax.set(ylim=(0,1),ylabel='F1 de localização 0+2');figure(fig)
    table([['Condição','k','TP','FP','FN','Precisão','Recall','F1']]+[[r['id'],r['condition']['k'],*[r['summary']['aggregate']['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],*[fmt(r['summary']['aggregate']['por_grupo']['individuos'][k]) for k in ('precisao','recall','f1')]] for r in trials])
    text('Sem escolha de vencedor no round0. Referência congelada e controle espacial podem ter entradas e pesos diferentes.')
    story.append(PageBreak());text('Normais, pequenos e classificação','Heading1')
    fig=Figure(figsize=(10,3));axes=fig.subplots(1,2);x=np.arange(len(trials))
    for c,color in [('0','#17834c'),('2','#365db0')]:
        axes[0].plot(x,[r['summary']['aggregate']['cobertura_por_classe'][c]['recall'] for r in trials],marker='o',label='Classe anotada '+c,color=color)
    axes[0].set(title='Recall de localização',ylim=(0,1));axes[0].legend(fontsize=8)
    applicable=[r for r in trials if r['summary']['per_class'] is not None]
    if applicable:
        for c in ('0','1','2'):axes[1].plot(range(len(applicable)),[r['summary']['per_class'][c]['f1'] for r in applicable],marker='o',label='Classe '+c)
        axes[1].legend(fontsize=8)
    else:axes[1].text(.1,.5,'Saída binária: subtipo não aplicável',transform=axes[1].transAxes)
    axes[1].set(title='F1 estrito por classe (diagnóstico)',ylim=(0,1))
    for ax in axes:ax.set_xticks(x,[r['id'] for r in trials],rotation=15,ha='right');ax.grid(alpha=.2)
    fig.tight_layout();figure(fig)
    table([['Condição','Classe0 localizada/GT','Classe2 localizada/GT','Erros 0/2 nos pares']]+[[r['id'],*[f"{r['summary']['aggregate']['cobertura_por_classe'][c]['localizadas']}/{r['summary']['aggregate']['cobertura_por_classe'][c]['anotacoes']}" for c in ('0','2')],r['summary']['aggregate']['classificacao_individuos']['pares_incorretos'] if r['summary']['aggregate']['classificacao_individuos'] else 'N/A'] for r in trials])
    text('Troca 0/2 conta como localização correta e erro de classe. Aglomerados não são indivíduos. Binário não identifica subtipo.')
    story.append(PageBreak());text('Resultados por participante','Heading1')
    groups=sorted(trials[0]['summary']['by_participant'],key=int);fig=Figure(figsize=(10,3));ax=fig.subplots()
    for r in trials:ax.plot(groups,[r['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] for g in groups],marker='o',label=r['id'])
    ax.set(ylim=(0,1),ylabel='F1 indivíduos 0+2',xlabel='Participante');ax.legend();ax.grid(alpha=.2);figure(fig)
    participant_rows=[['Participante']+[label for r in trials for label in (r['id']+' F1',r['id']+' pequenos/GT')]]
    for g in groups:
        line=[g]
        for r in trials:
            result=r['summary']['by_participant'][g]
            line.extend([fmt(result['por_grupo']['individuos']['f1']),f"{result['cobertura_por_classe']['2']['localizadas']}/{result['cobertura_por_classe']['2']['anotacoes']}"])
        participant_rows.append(line)
    table(participant_rows)
    story.append(PageBreak());text('Onde os pequenos deixam de ter uma caixa válida','Heading1')
    names={'proposals':'Propostas','accepted':'Após corte SVM','classified_individuals':'Após classe 0/2','individual_output':'Após supressão/saída','native_output':'Saída nativa'}
    stages=list(dict.fromkeys(s for r in trials for s in r['stages']));fig=Figure(figsize=(10,3));ax=fig.subplots()
    for r in trials:
        values=[r['stages'].get(s,{}).get('2',{}).get('covered',np.nan) for s in stages]
        ax.plot(range(len(stages)),values,marker='o',label=r['id'])
    ax.set_xticks(range(len(stages)),[names.get(s,s) for s in stages],rotation=10,ha='right');ax.set_ylabel('GT classe2 com ao menos uma caixa IoU>=0,5');ax.legend();ax.grid(alpha=.2);figure(fig)
    table([['Condição','Estágio','Cobertura 0','Cobertura 2']]+[[r['id'],names.get(s,s),*[f"{counts[c]['covered']}/{counts[c]['annotations']}" for c in ('0','2')]] for r in trials for s,counts in r['stages'].items()])
    text('Cobertura NÃO exclusiva: uma proposta pode cobrir mais de uma anotação. Não é recall final; diferenças de estágios não são causas aditivas.')
    if plan['variant']=='classico':text('Nos clássicos, etapas internas anteriores à saída nativa não estão instrumentadas; não atribuir sua perda ao SVM ou à geração bruta.')
    text('Tempo do subprocesso de inferência, incluindo inicialização/leitura, mas excluindo agregação temporal e relatórios: '+ '; '.join(f"{r['id']}: {r['seconds']:.2f}s" for r in trials)+'. Não comparar como benchmark end-to-end.')
    story.append(PageBreak());text('Exemplo rastreável e limites','Heading1')
    cards=read(batch/'imagens/manifesto.json');first_rows=read(batch/f"predicoes_{trials[0]['id']}.json")
    chosen=next((r for r in first_rows if any(int(a[0])==2 for a in r['annotations'])),first_rows[0])
    card=next(c for c in cards if c['config']==trials[0]['id'] and str(c['participant'])==str(chosen['participant']) and c['frame']==chosen['frame_index'])
    text(f"Primeiro alvo com classe2 nesta ordem de dados: {chosen['id']}; condição {trials[0]['id']}. Exemplo ilustrativo, não seleção por aparência.")
    story.append(Image(str(batch/'imagens'/card['src']),width=720,height=290))
    text('Anotações à esquerda; detecções à direita. Verde0, vermelho1, azul2; saída binária não distingue subtipos.')
    text('Dados historicamente expostos; este painel de desenvolvimento não é avaliação externa. Nenhuma alteração nas anotações originais. Próxima etapa: propostas espaciais por família, após conferir estes controles.')
    pdf=batch/'relatorio.pdf';SimpleDocTemplate(str(pdf),pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=28,bottomMargin=28).build(story)
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(str(pdf));folder=batch/'relatorios';folder.mkdir(exist_ok=True)
    for i,page in enumerate(doc):page.render(scale=1.2).to_pil().save(folder/f'pagina_{i+1:02d}.png')
    pages=len(doc);doc.close();source=Path(__file__);digest=file_digest(source)
    archive=ROOT/'scripts/historico/relatorios_pequenos'/digest/source.name;archive.parent.mkdir(parents=True,exist_ok=True)
    if archive.exists() and file_digest(archive)!=digest:raise ValueError('report archive changed')
    if not archive.exists():archive.write_bytes(source.read_bytes())
    inputs={p.name:file_digest(p) for p in [batch/'plano.json',batch/'resumo.json',batch/'imagens/manifesto.json']}
    inputs={('imagens/manifesto.json' if k=='manifesto.json' else k):v for k,v in inputs.items()}
    verification=dict(pages=pages,rendered=True,visual_review='pending',pdf_sha256=file_digest(pdf),generator_sha256=digest,generator_archive=str(archive),input_sha256=inputs)
    save(batch/'verificacao_pdf.json',verification);return verification
