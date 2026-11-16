"""Selection/final reports from saved predictions, with no detector execution."""
import io,html,json
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest


def report(batch):
    batch=Path(batch);plan=read(batch/'plano.json');data=read(batch/'resumo.json');rows=data['trials']
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='Normal'):
        story.extend([Paragraph(html.escape(str(value)),styles[style]),Spacer(1,8)])
    def page(title):
        story.append(PageBreak());text(title,'Heading1')
    def table(values,widths=None):
        cells=[[Paragraph(html.escape(str(v)),styles['BodyText']) for v in row] for row in values]
        item=Table(cells,colWidths=widths,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcecf0')),('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
        story.extend([item,Spacer(1,9)])
    def figure(fig,height):
        buf=io.BytesIO();fig.tight_layout();fig.savefig(buf,format='png',dpi=120);buf.seek(0);buffers.append(buf)
        story.extend([Image(buf,width=740,height=height),Spacer(1,8)])
    def fmt(x):return 'N/A' if x is None else f'{x:.4f}'
    ids=[r['id'] for r in rows];positions=np.arange(len(rows))
    phase={'selection_images':'Seleção em imagens','selection':'Vídeos de seleção','final':'Vídeos finais'}[plan['phase']]
    text(f"Pequenos | {plan['family']} | {plan['variant']} | {phase}",'Title')
    text('F1 de indivíduos0+2; IoU≥0,50; pareamento exclusivo. Contagens somadas antes das métricas. Dados historicamente expostos.')
    text('frozen: referência anterior; k1: controle espacial reajustado nos híbridos; demais IDs: candidatas do ciclo de pequenos. Não há novos treinos neste painel.')
    if plan['phase']=='final':text('Escolha congelada antes do painel final: '+plan['freeze']['winner']+'. Não selecionar novamente por estes resultados.')
    else:text('Candidata só pode ser promovida nos vídeos de seleção se superar os dois controles; empate mantém frozen.')
    fig=Figure(figsize=(11,2.6));ax=fig.subplots()
    ax.bar(ids,[r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for r in rows],color='#168982');ax.bar_label(ax.containers[0],fmt='%.3f')
    ax.set(ylim=(0,1),ylabel='F1 indivíduos0+2');figure(fig,170)
    table([['Condição','TP','FP','FN','Precisão','Recall','F1']]+[[r['id'],*[r['summary']['aggregate']['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],*[fmt(r['summary']['aggregate']['por_grupo']['individuos'][k]) for k in ('precisao','recall','f1')]] for r in rows],[115,100,100,100,100,100,100])
    page('Normais, pequenos e classificação')
    fig=Figure(figsize=(11,3));axes=fig.subplots(1,2)
    for c in ('0','2'):
        axes[0].plot(positions,[r['summary']['aggregate']['cobertura_por_classe'][c]['recall'] for r in rows],marker='o',label='Anotação '+c)
    for c in ('0','1','2'):
        values=[r['summary']['per_class'][c]['f1'] if r['summary']['per_class'] else np.nan for r in rows]
        axes[1].plot(positions,values,marker='o',label='Classe '+c)
    for ax in axes:ax.set_xticks(positions,ids,rotation=20);ax.set_ylim(0,1);ax.legend();ax.grid(alpha=.2)
    axes[0].set_ylabel('Recall de localização');axes[1].set_ylabel('F1 estrito por classe (diagnóstico)')
    figure(fig,205)
    table([['Condição','Classe0 localizada / GT','Classe2 localizada / GT','Erros0/2 nos pares']]+[[r['id'],*[f"{r['summary']['aggregate']['cobertura_por_classe'][c]['localizadas']}/{r['summary']['aggregate']['cobertura_por_classe'][c]['anotacoes']}" for c in ('0','2')],r['summary']['aggregate']['classificacao_individuos']['pares_incorretos'] if r['summary']['aggregate']['classificacao_individuos'] else 'N/A'] for r in rows],[115,220,220,160])
    text('Saídas binárias não distinguem subtipos: F1 estrito/matriz0/2 não aplicáveis. A troca0/2 corretamente localizada continua sendo TP de indivíduo. GT conta ocorrências em quadros, não identidades rastreadas.')
    page('Diferenças entre participantes')
    groups=sorted(rows[0]['summary']['by_participant'],key=int)
    fig=Figure(figsize=(11,3));axes=fig.subplots(1,2)
    for ax,small in zip(axes,(False,True)):
        matrix=np.array([[r['summary']['by_participant'][g]['cobertura_por_classe']['2']['recall'] if small else r['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] for r in rows] for g in groups],dtype=float)
        ax.imshow(matrix,vmin=0,vmax=1,cmap='YlGnBu',aspect='auto');ax.set_xticks(positions,ids,rotation=25);ax.set_yticks(range(len(groups)),groups)
        ax.set_title('Classe2 localizada / GT' if small else 'F1 indivíduos0+2')
        for y,g in enumerate(groups):
            for x,r in enumerate(rows):
                cov=r['summary']['by_participant'][g]['cobertura_por_classe']['2']
                label=f"{cov['localizadas']}/{cov['anotacoes']}" if small else fmt(matrix[y,x])
                ax.text(x,y,label,ha='center',va='center',fontsize=8,color='white' if matrix[y,x]>.6 else 'black')
    figure(fig,270)
    text('Suporte zero aparece como0/0, sem recall definido. Quadros vizinhos são correlacionados; o participante é a unidade de agrupamento.')
    page('Configurações, modelos e proveniência')
    table([['ID','k','Agregação','Escala caixa','Peso2','Proposta']]+[[c['id'],c['k'],c['method'],c.get('box_scale','legado'),c.get('small_weight','legado'),json.dumps(c.get('profile'),ensure_ascii=False)] for c in plan['conditions']],[95,35,110,70,50,355])
    text('Referência frozen usa replay das previsões históricas com correspondência de amostras, anotações, configuração e modelo conferida. Nas etapas de vídeo, a referência é reexportada sobre os pixels originais. Não é uma nova inferência histórica.')
    if plan.get('identical_condition_replay'):
        text('A condição r4c01 é idêntica à referência frozen: mesmos parâmetros e código nativo, sem novas propostas ou ajuste das caixas. Ambas reutilizam as mesmas predições históricas verificadas; não são execuções independentes. Não há tempo novo de inferência para r4c01.')
    text('Modelos novos: pesos completos do round4, treinados somente nos nove participantes de desenvolvimento. Nenhum participante deste painel entrou no ajuste do SVM. A shortlist já foi explorada; não é validação confirmatória inédita.' if plan['variant']=='hibrido' else 'Clássico: sem treinamento SVM. Configurações fixadas no desenvolvimento e avaliadas neste painel. A shortlist já foi explorada; não é validação confirmatória inédita.')
    text('A inferência não recebe anotações. Imagens temporais são agregadas na geometria do quadro alvo; detecções são exibidas sobre o quadro original. Anotações e vídeos originais permanecem inalterados.')
    page('Incerteza, custo e decisão')
    intervals=data.get('bootstrap',{})
    table([['Condição','IC95% exploratório ΔF1 vs frozen','Inferência (s)']]+[[r['id'],str(intervals.get(r['id'],{}).get('interval_95','N/A')),fmt(r['seconds'])] for r in rows],[115,440,160])
    text('Bootstrap pareado por participante,2000 réplicas. Não corrige escolha adaptativa ou exposição anterior. Poucos participantes limitam conclusões. Tempos excluem decodificação, codificação e avaliação; concorrência impede interpretá-los como benchmark isolado. Replay não tem tempo novo de inferência.')
    if plan['phase']=='final':text('Modelo congelado: '+plan['freeze']['winner']+'. Uma candidata com F1 maior neste painel não altera a decisão anterior.')
    else:text('A seleção usa F1 agrupado; mostrar também pequenos, falsos positivos e variação entre participantes. Uma candidata perdedora permanece na comparação visual.')
    text('PDF regenerável a partir de plano/resumo/galeria salvos. Falha documental não exige repetir treinamento ou detecção.')
    page('Exemplo visual rastreável')
    cards=read(batch/'imagens/manifesto.json');card=next(c for c in cards if c['config']=='frozen')
    text(f"Referência frozen; participante{card['participant']}; quadro{card['frame']}. Primeiro item salvo, sem escolha pelo aspecto visual.")
    story.append(Image(str(batch/'imagens'/card['src']),width=740,height=298))
    text('Anotações à esquerda e detecções à direita. Verde0, vermelho1, azul2; binário prevê indivíduos sem subtipo. Galeria completa e MP4 acessíveis pelo índice do lote. Detecção quadro a quadro não é rastreamento.')
    path=batch/'relatorio.pdf';SimpleDocTemplate(str(path),pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=24,bottomMargin=24).build(story)
    import pypdfium2 as pdfium
    document=pdfium.PdfDocument(str(path));rendered=batch/'relatorios';rendered.mkdir(exist_ok=True)
    for i,page in enumerate(document):page.render(scale=1.2).to_pil().save(rendered/f'pagina_{i+1:02d}.png')
    count=len(document);document.close()
    source=Path(__file__);digest=file_digest(source);archive=ROOT/'scripts/historico/relatorios_pequenos_paineis'/digest/source.name
    archive.parent.mkdir(parents=True,exist_ok=True)
    if not archive.exists():archive.write_bytes(source.read_bytes())
    save(batch/'verificacao_pdf.json',dict(pages=count,pdf_sha256=file_digest(path),visual_review='pending',generator_sha256=digest,generator_archive=str(archive),input_sha256={n:file_digest(batch/n) for n in ('plano.json','resumo.json','imagens/manifesto.json')}))
    return path
