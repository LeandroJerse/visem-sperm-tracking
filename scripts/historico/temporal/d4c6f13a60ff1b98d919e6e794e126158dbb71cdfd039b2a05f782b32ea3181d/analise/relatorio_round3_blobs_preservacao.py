"""Report localization independently of class 0/2 mistakes."""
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
    def bars(rows):
        fig=Figure(figsize=(10,2.3));FigureCanvasAgg(fig);ax=fig.subplots();bar=ax.bar([r['id'] for r in rows],[r['aggregate']['por_grupo']['individuos']['f1'] for r in rows],color='#147d92');ax.bar_label(bar,fmt='%.4f');ax.set(ylim=(0,1),ylabel='F1 indivíduos (0 e 2)')
        b=BytesIO();fig.savefig(b,format='png',dpi=150,bbox_inches='tight');b.seek(0);buffers.append(b);story.extend([Image(b,width=730,height=160),Spacer(1,10)])
    def metrics(rows):
        body=[]
        for r in rows:
            a=r['aggregate'];m=a['por_grupo']['individuos'];s=a['cobertura_por_classe']['2']
            body.append([r['id'],*[f'{m[k]:.4f}' for k in ('precisao','recall','f1')],*[m[k] for k in ('tp','fp','fn')],f"{s['localizadas']}/{s['anotacoes']}",a['classificacao_individuos']['pares_incorretos']])
        table([['Condição','Precisão','Recall','F1','TP','FP','FN','Pequenos','Erros0/2']]+body)
    internal=[{'id':t['id'],**t['summary']} for t in d['internal']]
    text('Blobs híbrido | round3 | preservar indivíduos','Title')
    text('Controle r3c01; recuperação conjunta r3c02-04; recuperação preservando a base r3c05-07. Cortes1,5/3/6 em cada estratégia. Sem mineração. A estratégia preservada mantém caixas/classes/escores da base e só acrescenta propostas escuras previstas como0/2, sem IoU>0,5 com a base.')
    text('<b>Regra solicitada:</b> troca entre0 e2 conta como indivíduo localizado e erro de classificação. Aglomerados1 separados. IoU>=0,50, pareamento exclusivo; TP/FP/FN somados antes das métricas.')
    bars(internal);metrics(internal)
    text('LOGO de seleção em133 quadros/nove participantes. Escolha: <b>'+d['decision']['selected']+'</b>. Exige F1 maior que controle sem queda de recall total/pequenos. Não houve promoção automática.')
    story.append(PageBreak());text('Localização versus classificação','Title')
    rows=[['Condição','0 localizado','2 localizado','0 previsto0','0 previsto2','2 previsto0','2 previsto2','Erros0/2']]
    for r in internal:
        a=r['aggregate'];m=a['classificacao_individuos']['matriz_confusao'];cov=a['cobertura_por_classe']
        rows.append([r['id'],f"{cov['0']['localizadas']}/{cov['0']['anotacoes']}",f"{cov['2']['localizadas']}/{cov['2']['anotacoes']}",m[0][0],m[0][1],m[1][0],m[1][1],m[0][1]+m[1][0]])
    table(rows)
    text('As duas colunas fora da diagonal são erros de classe, mas entram nos TP de localização. A matriz só contém indivíduos pareados; não inclui perdas nem falsos positivos. Classes previstas não são corrigidas com a anotação.')
    metrics([{'id':'Regra aninhada',**d['nested']}])
    text('<b>Escolhas por participante excluído:</b> '+ '; '.join(f["held_out"]+': '+f['selected'] for f in d['fold_choices'])+'. Cada escolha usa somente os demais participantes.')
    story.append(PageBreak());text('Painel externo descritivo','Title')
    text('45 quadros dos participantes12/30/47, historicamente observados. Controle e escolha avaliados após seleção interna. Cinco clássicos reutilizados como referência. O painel não decide a configuração; alternativas não selecionadas não são avaliadas aqui.')
    rows=d['external']+d['classics'];bars(rows);metrics(rows)
    text('A classificação0/2 permanece separada da detecção. Liderar uma tabela não significa superioridade estatística nem desempenho satisfatório nos pequenos.')
    story.append(PageBreak());text('Participantes, auditoria e limites','Title')
    selected=next(r for r in d['external'] if r['id']==d['decision']['selected'])
    table([['Participante','F1','TP','FP','FN','Pequenos','Erros0/2']]+[[g,f"{s['por_grupo']['individuos']['f1']:.4f}",*[s['por_grupo']['individuos'][k] for k in ('tp','fp','fn')],f"{s['cobertura_por_classe']['2']['localizadas']}/{s['cobertura_por_classe']['2']['anotacoes']}",s['classificacao_individuos']['pares_incorretos']] for g,s in selected['by_video'].items()])
    table([['Condição externa','F1 aglomerados']]+[[r['id'],str(r['aggregate']['por_grupo']['aglomerados']['f1'])] for r in d['external']])
    text(f"{d['fits']} ajustes reais de pipeline, compartilhados entre cortes/estratégias. Base preservada conferida em {d['preserved_checks']} inferências de validação. Quatro controles OOF reproduzidos; controle externo reproduzido. Modelos completos anteriores reutilizados com hashes; composição salva separadamente.")
    text('Validação aninhada separa ajuste e escolha do participante avaliado. Não apaga exposição histórica, escolha adaptativa de configurações ou diagnósticos anteriores. Nenhuma alegação de significância. Sem benchmark de tempo isolado.')
    text('Preservar detecções evita sua remoção, mas também preserva falsos positivos da base. Novas caixas podem acrescentar falsos positivos e mudar o pareamento exclusivo. Ganho de recall não garante F1 maior; o experimento testa essa troca.')
    text('Plano e fontes congelados em plano.json; predições em predicoes_*.json; modelos em algoritmos/hibridos/modelos/blobs/round3. Galeria em imagens/index.html com anotações/detecções no padrão clássico. JSON reavaliados, hashes conferidos, modelos recarregados verificados. Sem vídeos ou exclusão de modelos anteriores.')
    def footer(canvas,doc):canvas.setFont('Helvetica',8);canvas.drawString(40,18,f'blobs | round3 | localização e classificação | página {doc.page}')
    SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=40,rightMargin=40,topMargin=28,bottomMargin=30).build(story,onFirstPage=footer,onLaterPages=footer)
    return target
