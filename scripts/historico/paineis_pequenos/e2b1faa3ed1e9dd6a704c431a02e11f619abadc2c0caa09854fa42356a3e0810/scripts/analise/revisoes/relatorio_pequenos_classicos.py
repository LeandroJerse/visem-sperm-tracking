"""Six-page small-cycle reports, generated strictly from saved outputs."""
import io,json,html
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest


def report_batch(batch):
    batch=Path(batch);plan=read(batch/'plano.json');summary=read(batch/'resumo.json');trials=summary['trials']
    if plan['variant']!='classico' or summary.get('fits',0)!=0:raise ValueError('classic report requires zero fits')
    hypotheses={1:'Novas propostas da mesma família recuperam indivíduos pequenos.',2:'Geometria mais justa altera cobertura e IoU, mantendo propostas.',3:'Reavaliação das configurações pré-selecionadas do detector clássico; sem treinamento.',4:'Comparação de propostas e entrada temporal no detector clássico; sem SVM.',5:'Seleção de configuração nos participantes internos e avaliação no participante externo; sem treinamento.'}
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='Normal'):story.append(Paragraph(html.escape(str(value)),styles[style]));story.append(Spacer(1,7))
    def table(rows,widths=None):
        normalized=[[Paragraph(html.escape(str(v)),styles['BodyText']) for v in row] for row in rows]
        item=Table(normalized,colWidths=widths,hAlign='LEFT');item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcecf0')),('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.append(item);story.append(Spacer(1,9))
    def fig(figure,height=210):
        buffer=io.BytesIO();figure.tight_layout();figure.savefig(buffer,format='png',dpi=120);buffer.seek(0);buffers.append(buffer);story.append(Image(buffer,width=740,height=height));story.append(Spacer(1,8))
    def page(title):story.append(PageBreak());text(title,'Heading1')
    ids=[r['id'] for r in trials];x=np.arange(len(ids))
    text(f"Pequenos | {plan['family']} | {plan['variant']} | round{plan['round']}",'Title')
    text(hypotheses[plan['round']]);text('Escopo: '+plan['evaluation_scope'])
    text('Indivíduos 0+2; IoU >=0,50; pareamento exclusivo. Dados de desenvolvimento historicamente expostos.')
    f=Figure(figsize=(11,2.8));ax=f.subplots();values=[r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for r in trials]
    ax.bar(ids,values,color='#148982');ax.set(ylim=(0,1),ylabel='F1 de localização 0+2');ax.bar_label(ax.containers[0],fmt='%.3f');fig(f,180)
    table([['Condição','TP','FP','FN','Precisão','Recall','F1']]+[[r['id'],*[r['summary']['aggregate']['por_grupo']['individuos'][k] if k in ('tp','fp','fn') else f"{r['summary']['aggregate']['por_grupo']['individuos'][k] or 0:.4f}" for k in ('tp','fp','fn','precisao','recall','f1')]] for r in trials],[150,65,65,65,105,105,105])
    page('Normais, pequenos e classificação')
    f=Figure(figsize=(11,3));axes=f.subplots(1,2)
    for c,color in (('0','#148982'),('2','#345fac')):
        axes[0].plot(ids,[r['summary']['aggregate']['cobertura_por_classe'][c]['recall'] or 0 for r in trials],marker='o',label='Classe '+c,color=color)
    axes[0].set(ylim=(0,1),ylabel='Recall de localização');axes[0].legend()
    applicable=all(r['summary']['per_class'] is not None for r in trials)
    if applicable:
        for c in ('0','1','2'):axes[1].plot(ids,[r['summary']['per_class'][c]['f1'] or 0 for r in trials],marker='o',label='Classe '+c)
        axes[1].legend()
    else:axes[1].text(.05,.5,'Saída binária: subtipo não aplicável',transform=axes[1].transAxes)
    axes[1].set(ylim=(0,1),ylabel='F1 estrito por classe (diagnóstico)')
    for ax in axes:ax.tick_params(axis='x',rotation=20)
    fig(f,215)
    table([['Condição','Classe0 localizada/GT','Classe2 localizada/GT','Erros de subtipo nos pares']]+[[r['id'],*[f"{r['summary']['aggregate']['cobertura_por_classe'][c]['localizadas']}/{r['summary']['aggregate']['cobertura_por_classe'][c]['anotacoes']}" for c in ('0','2')],r['summary']['aggregate']['classificacao_individuos']['pares_incorretos'] if r['summary']['aggregate']['classificacao_individuos'] else 'N/A'] for r in trials],[150,190,190,230])
    page('Variação entre participantes')
    groups=sorted(trials[0]['summary']['by_participant'],key=int)
    f=Figure(figsize=(11,5));axes=f.subplots(1,2)
    matrix=np.array([[r['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] or 0 for r in trials] for g in groups]);small=np.array([[r['summary']['by_participant'][g]['cobertura_por_classe']['2']['recall'] or 0 for r in trials] for g in groups])
    for ax,data,title in zip(axes,(matrix,small),('F1 indivíduos','Recall pequenos')):
        ax.imshow(data,vmin=0,vmax=1,cmap='YlGnBu',aspect='auto');ax.set_xticks(x,ids,rotation=35,ha='right');ax.set_yticks(range(len(groups)),groups);ax.set(title=title,ylabel='Participante')
        for y,g in enumerate(groups):
            for xx,r in enumerate(trials):
                coverage=r['summary']['by_participant'][g]['cobertura_por_classe']['2']
                label=f'{data[y,xx]:.2f}' if title.startswith('F1') else f"{coverage['localizadas']}/{coverage['anotacoes']}"
                ax.text(xx,y,label,ha='center',va='center',fontsize=7,color='white' if data[y,xx]>.6 else 'black')
    fig(f,360);text('Os participantes são as unidades de agrupamento. Quadros próximos não são amostras independentes; suporte zero aparece como 0/0, sem recall definido.')
    page('Cobertura de propostas e perdas por estágio')
    stage_names=['proposals','classified_individuals','individual_output'];short=['Propostas','Classe 0/2','Saída']
    f=Figure(figsize=(11,3));ax=f.subplots()
    for r in trials:ax.plot(short,[r['stages'].get(s,{}).get('2',{}).get('covered',np.nan) for s in stage_names],marker='o',label=r['id'])
    ax.set(ylabel='GT pequenos com caixa IoU>=0,50');ax.legend(ncol=4,fontsize=8);ax.grid(alpha=.2);fig(f,210)
    table([['Condição','Propostas totais','Cobertura0+2','Cobertura2','Extração/cache (s)']]+[[r['id'],r.get('proposal_totals',{}).get('proposals','N/A'),r.get('proposal_totals',{}).get('covered','N/A'),r.get('proposal_totals',{}).get('small','N/A'),f"{r['seconds']:.2f}"] for r in trials],[150,150,150,150,160])
    text('Cobertura não exclusiva não é recall final. Estágios ausentes não foram medidos. No nested_selection, totais globais de propostas não representam uma configuração única. Tempo inclui extração/leitura de cache e não é benchmark completo de inferência.')
    page('Configurações, incerteza e limites')
    table([['ID','Entrada k','Escala caixa','Peso2','Perfil espacial']]+[[c['id'],c['k'],c.get('box_scale',1),c.get('small_weight',1),json.dumps(c.get('profile'),ensure_ascii=False,sort_keys=True)] for c in plan['conditions']],[100,65,75,65,455])
    text('Detector clássico: não há treinamento de SVM, escolha de C ou ajuste de corte. Rounds1 a4 comparam configurações no desenvolvimento. Round5 seleciona a configuração nos participantes internos e avalia o participante externo. A avaliação continua exploratória porque a lista de candidatas foi escolhida adaptativamente no desenvolvimento.')
    intervals='; '.join(f"{cid}: [{v['interval_95'][0]:+.3f}, {v['interval_95'][1]:+.3f}]" for cid,v in summary.get('bootstrap',{}).items() if v.get('interval_95') is not None)
    text('IC95% exploratório de delta F1 contra k1, bootstrap pareado por participante (2000 réplicas, seed42): '+intervals)
    if summary.get('invalid'):text('Condições não executáveis, sem truncamento ou exclusão de quadros: '+str(summary['invalid']))
    page('Exemplo rastreável e interpretação')
    cards=read(batch/'imagens/manifesto.json');card=next(c for c in cards if c['config']=='k1')
    text(f"Controle k1; participante {card['participant']}; quadro {card['frame']}. Primeiro item salvo, sem escolha por aparência.")
    story.append(Image(str(batch/'imagens'/card['src']),width=740,height=298));story.append(Spacer(1,10))
    text('Anotações à esquerda; detecções à direita. Verde0, vermelho1, azul2. Classes atribuídas pelas regras do detector clássico.')
    text('Maior F1 agregado não prova melhora dos pequenos. Comparar também localizadas/GT, falsos positivos e distribuição entre participantes. Nenhum resultado deste desenvolvimento autoriza ajuste pelo painel final ou promoção automática.')
    pdf=batch/'relatorio.pdf';SimpleDocTemplate(str(pdf),pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=25,bottomMargin=25).build(story)
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(str(pdf));out=batch/'relatorios';out.mkdir(exist_ok=True)
    for i,page in enumerate(doc):page.render(scale=1.2).to_pil().save(out/f'pagina_{i+1:02d}.png')
    pages=len(doc);doc.close();source=Path(__file__);h=file_digest(source);archive=ROOT/'scripts/historico/relatorios_pequenos_ciclo'/h/source.name;archive.parent.mkdir(parents=True,exist_ok=True)
    if not archive.exists():archive.write_bytes(source.read_bytes())
    result=dict(pages=pages,visual_review='pending',pdf_sha256=file_digest(pdf),generator_sha256=h,generator_archive=str(archive),input_sha256={name:file_digest(batch/name) for name in ('plano.json','resumo.json','imagens/manifesto.json')})
    save(batch/'verificacao_pdf.json',result);return result
