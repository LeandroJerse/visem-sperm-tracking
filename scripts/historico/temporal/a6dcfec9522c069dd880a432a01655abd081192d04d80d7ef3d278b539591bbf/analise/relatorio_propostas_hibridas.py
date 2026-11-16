"""Generate separate, reproducible PDFs for the proposal audit."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT = Path(__file__).resolve().parents[2]
MODES = ('none','polarity','local_geometry')
LABELS = ('Atual','Duas polaridades','Local + caixas')
COLORS = ('#64748b','#0284c7','#0f766e')


def generate(family):
    directory = ROOT/f'resultados/frame-to-frame/{family}_hibrido/diagnostico_propostas'
    data = json.loads((directory/'summary.json').read_text(encoding='utf-8'))
    plt.rcParams.update({'font.size':10})
    fig, axes = plt.subplots(1,2,figsize=(10,3.4))
    for ax, split, title in zip(axes, ('train','validation'), ('Treino — 133 quadros','Exploratório — 45 quadros')):
        for index, (mode,label,color) in enumerate(zip(MODES,LABELS,COLORS)):
            values = [100*data['by_split'][split][mode]['coverage'][k]['fraction'] for k in ('individuals','small')]
            bars = ax.bar(np.arange(2)+(index-1)*.24,values,.24,label=label,color=color)
            ax.bar_label(bars,fmt='%.1f',fontsize=8,padding=2)
        ax.set(xticks=[0,1],xticklabels=['Todos os indivíduos','Pequenos'],ylim=(0,108),title=title,ylabel='Anotações cobertas (%)')
        ax.spines[['top','right']].set_visible(False)
    axes[0].legend(fontsize=8,loc='upper left')
    fig.tight_layout(); fig.savefig(directory/'cobertura.png',dpi=150); plt.close(fig)
    groups = list(data['by_participant'])
    fig, ax = plt.subplots(figsize=(10,3.3))
    for index,(mode,label,color) in enumerate(zip(MODES,LABELS,COLORS)):
        values = [100*(data['by_participant'][g][mode]['coverage']['small']['fraction'] or 0) for g in groups]
        ax.bar(np.arange(len(groups))+(index-1)*.24,values,.24,label=label,color=color)
    ax.set(xticks=np.arange(len(groups)),xticklabels=groups,ylim=(0,110),ylabel='Pequenos cobertos (%)',xlabel='Participante',title='Distribuição da cobertura dos pequenos')
    ax.legend(fontsize=8); ax.spines[['top','right']].set_visible(False)
    fig.tight_layout(); fig.savefig(directory/'participantes.png',dpi=150); plt.close(fig)
    styles = getSampleStyleSheet()
    story = []
    def paragraph(text,style='BodyText'):
        story.append(Paragraph(text,styles[style])); story.append(Spacer(1,8))
    def table(rows,widths=None):
        item=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e2e8f0')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),.5,colors.grey)]))
        story.extend([item,Spacer(1,10)])
    paragraph(f'{family.capitalize()} + SVM: diagnóstico de propostas','Title')
    paragraph('04/10/2026 · Etapa anterior a novo treinamento · Algoritmo independente')
    paragraph('<b>Pergunta:</b> quantos indivíduos anotados chegam à etapa de classificação? Uma anotação está coberta quando existe alguma proposta com IoU maior ou igual a 0,50. A métrica admite que uma proposta cubra mais de uma anotação: é cobertura potencial, não recall final nem precisão.')
    paragraph('As opções acrescentam propostas do mesmo método nas polaridades clara e escura. A terceira condição acrescenta contraste local, correção de fundo e margem de caixa. As caixas antigas são preservadas; apenas duplicatas exatas são removidas. Não há fusão entre algoritmos.')
    story.append(Image(str(directory/'cobertura.png'),width=490,height=167))
    paragraph('Custo no painel exploratório','Heading2')
    table([['Condição','Candidatos/quadro','Tempo médio (s)']]+[[label,f"{data['by_split']['validation'][mode]['candidates_per_frame']:.1f}",f"{data['by_split']['validation'][mode]['seconds_per_frame']:.3f}"] for mode,label in zip(MODES,LABELS)])
    paragraph('Tempos incluem somente geração de propostas, sem leitura de imagens, atributos ou SVM. Uma execução por quadro, com ordem alternada. Processos de métodos distintos puderam concorrer por CPU; estes tempos descrevem esta execução e não constituem benchmark isolado.')
    paragraph('<b>Limite:</b> aumento de cobertura acompanhado de muitas propostas pode elevar falsos positivos e custo do SVM. Nenhuma configuração foi selecionada e nenhum modelo foi retreinado. Não se afirma superioridade de detecção final.')
    story.append(PageBreak())
    paragraph('Participantes e rastreabilidade','Title')
    story.append(Image(str(directory/'participantes.png'),width=490,height=162))
    rows=[['Participante','Partição','Pequenos','Atual','Polaridades','Local + caixas']]
    for g in groups:
        group=data['by_participant'][g]
        count=group['none']['coverage']['small']['total']
        rows.append([g,'Exploratório' if g in ('12','30','47') else 'Treino',str(count)]+[f"{group[m]['coverage']['small']['covered']}/{count}" for m in MODES])
    table(rows)
    paragraph('Zero anotações significa ausência de suporte, não desempenho zero. Quadros do mesmo vídeo são correlacionados: as contagens são ocorrências anotadas, não indivíduos únicos. O painel exploratório tem apenas três participantes e já foi observado em experimentos anteriores.')
    paragraph('<b>Arquivos auditáveis:</b> plan.json registra configuração, condições e hashes do código; frames.json contém quantidade de propostas, tempo e melhor IoU por anotação; summary.json agrega por partição e participante; integrity.json confirma preservação de imagens, anotações e artefatos congelados.')
    paragraph(f'<b>Código:</b> algoritmos/hibridos/{family}.py e recuperacao.py. Executor: scripts/hibridos/avaliar_propostas.py. Relatório: scripts/analise/relatorio_propostas_hibridas.py. Esta avaliação diagnóstica não cria nem renomeia rounds.')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.drawString(45,25,f'{family} | Diagnóstico exploratório | Página {doc.page}')
    SimpleDocTemplate(str(directory/'relatorio.pdf'),rightMargin=45,leftMargin=45,topMargin=38,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)


if __name__=='__main__':
    for family in ('limiarizacao','blobs','watershed'):
        generate(family)
