"""Separate reports for conservative, training-selected proposal filters."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT=Path(__file__).resolve().parents[2]


def generate(family):
    directory=ROOT/f'resultados/frame-to-frame/{family}_hibrido/diagnostico_filtragem'
    data=json.loads((directory/'summary.json').read_text(encoding='utf-8'))
    plan=json.loads((directory/'plan.json').read_text(encoding='utf-8'))
    chosen=data['chosen']; train=data['by_split']['train']; val=data['by_split']['validation']
    names=list(train)
    fig,axes=plt.subplots(1,2,figsize=(10,3.4))
    colors_bar=['#0f766e' if n==chosen else '#94a3b8' for n in names]
    bars=axes[0].bar(names,[train[n]['candidates_per_frame'] for n in names],color=colors_bar)
    axes[0].bar_label(bars,fmt='%.0f',fontsize=8)
    axes[0].set(ylabel='Candidatos por quadro',title='Custo das condições no treino')
    for key,label,color in [('individuals','Indivíduos','#0284c7'),('small','Pequenos','#0f766e')]:
        values=[100*train[n]['coverage'][key]['covered']/train[n]['coverage'][key]['total'] for n in names]
        axes[1].plot(names,values,'o-',label=label,color=color)
    axes[1].set(ylim=(0,105),ylabel='Cobertura (%)',title='Cobertura no treino')
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.tick_params(axis='x',rotation=45,labelsize=8);ax.spines[['top','right']].set_visible(False)
    fig.tight_layout();fig.savefig(directory/'treino.png',dpi=150);plt.close(fig)
    styles=getSampleStyleSheet();story=[]
    def p(text,style='BodyText'):
        story.extend([Paragraph(text,styles[style]),Spacer(1,8)])
    def table(rows):
        tab=Table(rows,repeatRows=1,hAlign='LEFT')
        tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e2e8f0')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8.5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        story.extend([tab,Spacer(1,9)])
    p(f'{family.capitalize()}: redução de propostas','Title')
    p('04/10/2026 · Filtro opcional · Sem treinamento do SVM')
    p('As propostas originais do detector permanecem intactas. Os filtros atuam somente nas propostas adicionais de recuperação. O contraste é o desvio padrão da intensidade na imagem original, normalizada entre 0 e 1. NMS remove sobreposições usando esse contraste para ordenar as caixas.')
    p('<b>Critério definido antes da avaliação:</b> escolher a menor quantidade média de propostas entre as condições que preservam cada anotação individual coberta no treino, com IoU >= 0,50. Não basta manter a mesma contagem total. Empates seguem a ordem dos perfis.')
    story.append(Image(str(directory/'treino.png'),width=490,height=167))
    p(f'Escolha usando somente os 133 quadros de treino: <b>{chosen}</b>.','Heading2')
    p(f"Parâmetros: {json.dumps(plan['profiles'][chosen],ensure_ascii=False)}.")
    a=val['raw'];b=val[chosen]
    reduction=100*(1-b['candidates_per_frame']/a['candidates_per_frame'])
    table([['Painel exploratório: 45 quadros','Sem filtro','Escolhido'],
        ['Candidatos por quadro',f"{a['candidates_per_frame']:.1f}",f"{b['candidates_per_frame']:.1f}"],
        ['Indivíduos cobertos',f"{a['coverage']['individuals']['covered']}/{a['coverage']['individuals']['total']}",f"{b['coverage']['individuals']['covered']}/{b['coverage']['individuals']['total']}"],
        ['Pequenos cobertos',f"{a['coverage']['small']['covered']}/{a['coverage']['small']['total']}",f"{b['coverage']['small']['covered']}/{b['coverage']['small']['total']}"],
        ['Indivíduos perdidos pelo filtro','0',str(b['coverage']['individuals']['lost_vs_raw'])]])
    p(f"Redução de propostas no painel: <b>{reduction:.3f}%</b>. Geração média: {b['generation_seconds']:.3f} s/quadro; filtro: {b['filter_seconds']:.3f} s/quadro. A filtragem ocorre depois da geração e acrescenta tempo nessa etapa. Menos candidatos podem reduzir o custo posterior de atributos/SVM; isso ainda não foi medido.")
    p('Cobertura de propostas não é detecção final: não inclui classificação nem pareamento exclusivo. O painel é conhecido e exploratório. O perfil não foi reajustado após a checagem. O modo padrão dos modelos congelados continua inalterado. Tempos são aproximados; processos podem compartilhar CPU, portanto não são benchmark isolado.')
    story.append(PageBreak())
    p('Decisão e distribuição por participante','Title')
    table([['Perfil no treino','Candidatos/quadro','Indivíduos perdidos','Pequenos perdidos']]+[
        [n,f"{train[n]['candidates_per_frame']:.1f}",str(train[n]['coverage']['individuals']['lost_vs_raw']),str(train[n]['coverage']['small']['lost_vs_raw'])] for n in names])
    p('raw: sem filtro. dedup95/dedup85: NMS com IoU 0,95/0,85. shape: NMS 0,85, lado mínimo de 6 pixels e razão entre lados <= 3. contrast01/02/04 acrescentam contraste mínimo de 0,01/0,02/0,04 a shape. São combinações de filtros; não isolam a causa de todas as perdas. Condições com perda no treino são inelegíveis.')
    table([['Participante','Partição','Pequenos antes','Pequenos depois','Indivíduos perdidos']]+[
        [g,'Exploratório' if g in ('12','30','47') else 'Treino',
         f"{r['raw']['coverage']['small']['covered']}/{r['raw']['coverage']['small']['total']}",
         f"{r[chosen]['coverage']['small']['covered']}/{r[chosen]['coverage']['small']['total']}",
         str(r[chosen]['coverage']['individuals']['lost_vs_raw'])] for g,r in data['by_participant'].items()])
    p('As contagens são ocorrências anotadas em quadros correlacionados, não indivíduos únicos. Preservação no treino não garante preservação em novos vídeos; por isso as perdas no painel são mostradas explicitamente.')
    p('<b>Rastreabilidade:</b> plan.json define as condições; training_selection.json é gravado antes da validação; frames.json registra cada comparação; cache/ guarda as caixas; codigo/ preserva o código usado; integrity.json verifica hashes dos dados e modelos anteriores. Não houve alteração nas imagens, anotações, SVMs ou rounds anteriores.')
    p('Código: algoritmos/hibridos/filtragem.py e módulos independentes. Executor: scripts/hibridos/avaliar_filtragem.py. Relatório gerado por scripts/analise/relatorio_filtragem_hibrida.py. Esta etapa diagnóstica não cria um round novo.')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(45,25,f'{family} | Filtragem de propostas | Página {doc.page}')
    SimpleDocTemplate(str(directory/'relatorio.pdf'),leftMargin=45,rightMargin=45,topMargin=35,bottomMargin=40).build(story,onFirstPage=footer,onLaterPages=footer)


if __name__=='__main__':
    for family in ('limiarizacao','blobs','watershed'):
        generate(family)
