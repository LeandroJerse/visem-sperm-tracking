"""Grouped-individual report generated exclusively from saved results."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import os,hashlib
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).resolve().parents[2]/'tmp/matplotlib'))
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from scripts.temporais.planos import ROOT,read,save


def report_focus(plan,trials):
    if plan.get('phase')=='final':
        winner=plan.get('freeze',{}).get('winner')
        selected=next((r for r in trials if r['id']==winner),None)
        if selected is None:raise ValueError('final report requires the frozen winner')
        return selected,'Configuração congelada na seleção'
    return max(trials,key=lambda r:r['summary']['aggregate']['por_grupo']['individuos']['f1'] or -1),'Melhor configuração nesta amostra'


def generate_report(batch: Path) -> Path:
    batch=Path(batch);data=read(batch/'resumo.json');plan=read(batch/'plano.json')
    styles=getSampleStyleSheet();story=[];buffers=[]
    def text(value,style='BodyText'):story.extend([Paragraph(escape(str(value)),styles[style]),Spacer(1,8)])
    def table(rows):
        t=Table(rows,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#173e50')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),6),('GRID',(0,0),(-1,-1),.3,colors.lightgrey)]));story.extend([t,Spacer(1,12)])
    fmt=lambda value:'—' if value is None else f'{value:.4f}'
    phases={'selection_images':'seleção em imagens','historical_panel':'painel histórico','selection':'vídeos de seleção','final':'vídeos finais'}
    phase=phases.get(plan.get('phase'),f'round{plan["round"]}')
    text(f'{plan["family"]} | {plan["variant"]} | {phase}','Title')
    text('Objetivo: melhorar a localização de indivíduos 0+2, preservando aglomerados e classificação como diagnósticos.')
    text('Escopo da avaliação: '+plan['evaluation_scope']+'. Dados com exposição histórica; resultados exploratórios.')
    text('Pareamento exclusivo, IoU >= 0,50. Troca 0/2 localizada conta como TP de indivíduo e erro de classificação separado. Contagens somadas antes do F1.')
    trials=data['trials'];fig=Figure(figsize=(10,3.2));FigureCanvasAgg(fig);ax=fig.subplots()
    names={'mean':'média','median':'mediana','extreme':'máximo (objetos claros)','aligned_mean':'média alinhada','aligned_median':'mediana alinhada','nlm':'NLM temporal'}
    variable=any(r['condition'].get('selection_mode')=='per_outer_fold' for r in trials)
    if variable:
        ax.bar(range(len(trials)),[r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for r in trials],color=['#227d9c','#e49c32'][:len(trials)])
        ax.set_xticks(range(len(trials)),['Controle k=1' if r['id']=='k1' else 'Seleção interna (k varia por fold)' for r in trials])
        ax.set_xlabel('Estratégia avaliada nos participantes externos')
    else:
        for method in sorted({r['condition']['method'] for r in trials}):
            rows=sorted([r for r in trials if r['condition']['method']==method],key=lambda r:r['condition']['k'])
            ax.plot([r['condition']['k'] for r in rows],[r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for r in rows],marker='o',label=names.get(method,method))
        ax.set_xlabel('k frames');ax.set_xticks(sorted({r['condition']['k'] for r in trials}));ax.legend(fontsize=8,ncol=3)
    ax.set(ylabel='F1 indivíduos 0+2',ylim=(0,1));ax.grid(alpha=.2)
    buf=BytesIO();fig.savefig(buf,format='png',dpi=130,bbox_inches='tight');buf.seek(0);buffers.append(buf);story.append(Image(buf,width=720,height=225))
    leader,leader_caption=report_focus(plan,trials)
    if plan.get('phase')=='final':
        metric=leader['summary']['aggregate']['por_grupo']['individuos']
        text(f"{leader_caption}: {leader['id']}; F1 final={fmt(metric['f1'])}. As demais condições são comparações; não há nova seleção pelo painel final.")
    else:text(data.get('analysis','Sem promoção automática; comparar ganho, perdas e custo.'))
    measured=[r for r in trials if r.get('seconds') is not None]
    if measured:
        text('Tempo cronometrado de preparação/despacho e detecção (segundos por configuração): '+ '; '.join(f"{r['id']}={r['seconds']:.1f}" for r in measured))
        text('Exclui decodificação anterior, treino e escrita de artefatos. Pode incluir cache e concorrência; não é benchmark isolado de desempenho.')
    else:text('Tempo de inferência não medido nesta avaliação de predições salvas. Não interpretar como custo zero.')
    story.append(PageBreak());text('Classes e incerteza da comparação','Heading1')
    fig=Figure(figsize=(10,3));FigureCanvasAgg(fig);axes=fig.subplots(1,2)
    chosen=sorted(trials,key=lambda r:-(r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0))[:6]
    positions=list(range(len(chosen)))
    for c,color in zip(('0','1','2'),('#17834c','#bb6930','#365db0')):
        values=[r['summary']['per_class'][c]['f1'] if r['summary']['per_class'] else float('nan') for r in chosen]
        axes[0].plot(positions,values,marker='o',label='Classe '+c,color=color)
    axes[0].set(ylim=(0,1),ylabel='F1 estrito (diagnóstico)',title='Até seis líderes; binário = não aplicável');axes[0].legend(fontsize=8)
    for c,color in zip(('0','2'),('#17834c','#365db0')):
        values=[r['summary']['aggregate']['cobertura_por_classe'][c]['recall'] for r in chosen]
        axes[1].plot(positions,values,marker='o',label='Anotação '+c,color=color)
    axes[1].set(ylim=(0,1),ylabel='Recall de localização',title='Normais e pequenos');axes[1].legend(fontsize=8)
    for axis in axes:axis.set_xticks(positions,[r['id'] for r in chosen],rotation=25,ha='right',fontsize=7);axis.grid(alpha=.2)
    fig.tight_layout();buf=BytesIO();fig.savefig(buf,format='png',dpi=130);buf.seek(0);buffers.append(buf);story.append(Image(buf,width=720,height=216))
    text('Intervalos exploratórios de 95% para delta F1 vs. k=1; bootstrap pareado por participante (2.000 réplicas). Não corrigem a seleção do melhor resultado.')
    intervals=[]
    for r in chosen:
        value=data.get('bootstrap',{}).get(r['id'],{}).get('interval_95')
        if value is not None:intervals.append(f"{r['id']}: [{value[0]:+.4f}, {value[1]:+.4f}]")
    text('; '.join(intervals))
    control=next(r for r in trials if r['id']=='k1') if any(r['id']=='k1' for r in trials) else trials[0]
    alternatives=[r for r in trials if r['id']!=control['id']]
    comparison_focus=leader if leader['id']!=control['id'] else None
    comparison_caption=leader_caption
    if comparison_focus is None and alternatives:
        comparison_focus=alternatives[0] if plan.get('phase')=='final' else max(alternatives,key=lambda r:r['summary']['aggregate']['por_grupo']['individuos']['f1'] or -1)
        comparison_caption='Alternativa temporal para comparação; controle continua selecionado' if plan.get('phase')=='final' else 'Melhor alternativa temporal; controle tem F1 maior ou igual'
    comparison_rows=[control]+([comparison_focus] if comparison_focus is not None else [])
    rows=[['Configuração','GT0 → 0','GT0 → 2','GT2 → 0','GT2 → 2','Erros 0/2','Acurácia nos pares']]
    for r in comparison_rows:
        classification=r['summary']['aggregate']['classificacao_individuos']
        if classification is not None:
            matrix=classification['matriz_confusao']
            rows.append([r['id'],*matrix[0],*matrix[1],classification['pares_incorretos'],fmt(classification['acuracia_condicional'])])
    if len(rows)>1:
        table(rows);text('Classificação somente nos pares localizados: acurácia exclui perdas e falsas detecções. Trocas 0/2 continuam sendo TP de localização.')
    else:text('Saída binária: classificação do subtipo 0/2 não aplicável. O gráfico de recall acima mede a localização das anotações de cada tipo.')
    for start in range(0,len(trials),10):
        story.append(PageBreak());text('Resultados por configuração','Heading1')
        rows=[['Configuração','k','Precisão','Recall','F1 0+2','TP','FP','FN','F1 0','F1 1','F1 2']]
        for r in trials[start:start+10]:
            m=r['summary']['aggregate']['por_grupo']['individuos'];pc=r['summary']['per_class']
            rows.append([r['id'],'por fold' if r['condition'].get('selection_mode')=='per_outer_fold' else r['condition']['k'],*[fmt(m[x]) for x in ('precisao','recall','f1')],*[m[x] for x in ('tp','fp','fn')],*[fmt(pc[str(c)]['f1']) if pc else 'N/A' for c in (0,1,2)]])
        table(rows);text('N/A: saída binária não distingue subclasses; seus códigos não demonstram classificação correta. F1 estrito por classe é diagnóstico, não critério de escolha.')
    story.append(PageBreak());text('Participantes, pequenos e limitações','Heading1')
    groups=list(control['summary']['by_participant']);fig=Figure(figsize=(10,2.3));FigureCanvasAgg(fig);ax=fig.subplots()
    for position,r in enumerate(comparison_rows):
        values=[r['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] for g in groups]
        ax.bar([i+(position-(len(comparison_rows)-1)/2)*.36 for i in range(len(groups))],[v if v is not None else float('nan') for v in values],width=.34,label=r['id'])
    ax.set_xticks(range(len(groups)),groups);ax.set(ylim=(0,1),xlabel='Participante',ylabel='F1 indivíduos 0+2');ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
    fig.tight_layout();buf=BytesIO();fig.savefig(buf,format='png',dpi=130);buf.seek(0);buffers.append(buf);story.append(Image(buf,width=720,height=165))
    for position,r in enumerate(comparison_rows):
        if position:story.append(PageBreak());text('Participantes — '+comparison_caption,'Heading1')
        text(r['id'],'Heading2');rows=[['Participante','F1 0+2','TP','FP','FN','Recall normal','Recall pequeno']]
        for group,s in r['summary']['by_participant'].items():
            m=s['por_grupo']['individuos'];cov=s['cobertura_por_classe']
            rows.append([group,fmt(m['f1']),m['tp'],m['fp'],m['fn'],fmt(cov['0']['recall']),fmt(cov['2']['recall'])])
        table(rows)
    text('F1 maior pode resultar de menos falsos positivos mesmo com menos indivíduos encontrados. Verificar TP/FN e pequenos. Bootstrap por participante não corrige busca adaptativa ou exposição anterior.')
    text('Métodos congelados nos rounds iniciais medem transferência de domínio, não generalização independente. Nenhum parâmetro é escolhido pelo painel final.')
    training_path=batch/'treinamento.json'
    if training_path.exists():
        training=read(training_path);story.append(PageBreak());text('Treinamento e separação dos participantes','Heading1')
        text('SVM com StandardScaler ajustado somente nos participantes de treino de cada fold. Aceitação de indivíduos originais 0/2; aglomerados e fundo relativo às anotações são negativos. Propostas ambíguas são excluídas; anotações originais preservadas.')
        text('Fundo relativo não é confirmação biológica de ausência. Amostragem com seed 42 + participante*10000 + quadro, máximo max(20, 3*positivos). Várias propostas do mesmo objeto não representam novos indivíduos.')
        text('Opções: '+str(plan.get('options',{})))
        text(f"Ajustes novos de pipeline: {training.get('fits')}; cabeças ajustadas: {training.get('head_fits')}; modelos reutilizados com identidade conferida: {training.get('cache_hits')}. Escopo: {training['scope']}.")
        if 'results' in training:
            text('LOGO de nove participantes. C e corte escolhidos nos escores OOF; o F1 após essa escolha é aparente. A confirmação aninhada é apresentada no round5.')
            rows=[['Entrada','C','Corte SVM','Propostas 0','Propostas 2','Negativos','Ambíguas']]
            for cid,item in training['results'].items():
                selected=item['selection'];counts=item.get('training_counts',{})
                rows.append([cid,selected['C'],fmt(selected['threshold']),*[counts.get(k,'N/D') for k in ('positive0','positive2','negative','ignored')]])
            table(rows)
        if 'folds' in training:
            text('LOGO externo de nove participantes; LOGO interno de oito. Entrada, C e corte são escolhidos sem o participante externo. A shortlist inicial já viu o desenvolvimento: a estimativa continua exploratória.')
            rows=[['Participante externo','Entrada escolhida','C','Corte','C controle','Corte controle']]
            for fold in training['folds']:
                selected=fold['chosen'];base=fold['control'];rows.append([fold['held'],selected['cid'],selected['C'],fmt(selected['threshold']),base['C'],fmt(base['threshold'])])
            table(rows)
    selection_path=batch/'selecao_interna.json'
    if selection_path.exists():
        story.append(PageBreak());text('Escolhas por participante externo','Heading1')
        text('Clássico sem treinamento: a entrada é escolhida pelo F1 agregado dos demais participantes. O participante externo não entra nessa escolha. A shortlist foi explorada anteriormente; não é teste inédito.')
        rows=[['Participante externo','Entrada escolhida','F1 nos demais','Participantes usados na escolha']]
        for fold in read(selection_path):
            rows.append([fold['held'],fold['chosen']['id'],fmt(fold['chosen']['f1']),', '.join(map(str,fold['training_participants']))])
        table(rows)
    while story and isinstance(story[-1],Spacer):story.pop()
    path=batch/'relatorio.pdf';SimpleDocTemplate(str(path),pagesize=landscape(A4),leftMargin=35,rightMargin=35,topMargin=28,bottomMargin=28).build(story)
    import pypdfium2
    document=pypdfium2.PdfDocument(str(path));rendered=batch/'relatorios';rendered.mkdir(exist_ok=True)
    for i in range(len(document)):
        page=document[i];bitmap=page.render(scale=1);bitmap.to_pil().save(rendered/f'pagina_{i+1:02d}.png');bitmap.close();page.close()
    source=Path(__file__).read_bytes();digest=hashlib.sha256(source).hexdigest()
    archive=ROOT/'scripts/historico/relatorios_temporais'/digest/'relatorio_temporal.py';archive.parent.mkdir(parents=True,exist_ok=True)
    if archive.exists():
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=digest:raise ValueError('report source archive changed')
    else:
        temporary=archive.with_name(f'.{os.getpid()}.tmp');temporary.write_bytes(source);temporary.replace(archive)
    inputs={name:hashlib.sha256((batch/name).read_bytes()).hexdigest() for name in ('plano.json','resumo.json','treinamento.json','selecao_interna.json') if (batch/name).exists()}
    save(batch/'verificacao_pdf.json',dict(pages=len(document),rendered=True,visual_review='pending',generator_sha256=digest,generator_archive=str(archive),input_sha256=inputs));document.close()
    return path
