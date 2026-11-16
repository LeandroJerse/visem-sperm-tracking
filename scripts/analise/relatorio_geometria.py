"""Regenerable PDF for a geometry-calibration batch, read from its saved summary."""
import io
import sys
from pathlib import Path

from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from scripts.temporais.planos import read, save

NAMES = {'yolo': 'YOLO', 'limiarizacao_hibrido': 'Limiar híbrido', 'blobs_hibrido': 'Blobs híbrido',
         'watershed_hibrido': 'Watershed híbrido'}
PHASES = {'selection_images': 'imagens de seleção', 'selection': 'vídeos de seleção', 'final': 'vídeos finais'}
PALETTE = ['#4d5d6c', '#2a8c82', '#c8743a']


def _fmt(value, digits=4):
    return 'indefinido' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def _individuals(condition):
    return condition['summary']['aggregate']['por_grupo']['individuos']


def _coverage(condition, label):
    c = condition['summary']['aggregate']['cobertura_por_classe'][label]
    return f"{c['localizadas']}/{c['anotacoes']}"


def report(batch) -> Path:
    batch = Path(batch)
    plan, summary = read(batch / 'plano.json'), read(batch / 'resumo.json')
    systems, phase = summary['systems'], summary['phase']
    conditions = list(plan['conditions'])
    labels = {name: f"a = {str(alpha).replace('.', ',')}" for name, alpha in plan['conditions'].items()}
    styles, story, buffers = getSampleStyleSheet(), [], []

    def text(value, style='Normal'):
        story.extend([Paragraph(value, styles[style]), Spacer(1, 7)])

    def figure(fig, height=300, shared_legend=None):
        if shared_legend is not None:
            fig.legend(*shared_legend.get_legend_handles_labels(), loc='upper center', ncol=3, fontsize=8, frameon=False)
            fig.tight_layout(rect=(0, 0, 1, 0.94))
        else:
            fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=140)
        buffer.seek(0)
        buffers.append(buffer)
        story.append(Image(buffer, width=740, height=height))

    def table(rows, widths=None):
        t = Table(rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), 8), ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfe7ea')),
                               ('ALIGN', (2, 1), (-1, -1), 'RIGHT')]))
        story.extend([t, Spacer(1, 8)])

    def grouped(ax, groups, series, title, ylabel='F1 de indivíduos 0+2', legend=True):
        width = 0.8 / len(series)
        for i, (name, values) in enumerate(series.items()):
            ax.bar([g + i * width for g in range(len(groups))], values, width, label=name, color=PALETTE[i % 3])
        ax.set_xticks([g + 0.4 - width / 2 for g in range(len(groups))], groups)
        ax.set_ylim(0, 1)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(axis='y', alpha=0.3)
        if legend:
            ax.legend(fontsize=8)

    ref = plan['reference']['reference_size']
    text(f'Calibração de geometria das caixas — {PHASES[phase]}', 'Title')
    text('<b>Objetivo.</b> Testar se aproximar o tamanho das caixas detectadas de uma constante dos participantes '
         'de treino aumenta o F1 de localização dos indivíduos (classes 0 e 2 agrupadas). Hipótese: as anotações '
         'seguem tamanho quase constante centrado na cabeça; o tamanho previsto diverge por participante.')
    text(f'<b>Mudança única.</b> tamanho\' = c + a·(tamanho − c), centro preservado, recorte na imagem. '
         f'Constante c = {_fmt(ref[0], 1)} × {_fmt(ref[1], 1)} px: mediana das medianas dos participantes de treino '
         f'{", ".join(plan["reference"]["participants"])}, classes 0 e 2. Só detecções de indivíduos são alteradas; '
         'aglomerados previstos ficam intactos. a = 1,0 é o controle (caixas idênticas às congeladas).')
    text('<b>Dados.</b> Caixas já salvas das escolhas congeladas de cada sistema; nenhuma inferência ou treino. '
         f'Quadros: {", ".join(f"{NAMES[s]} {r["frames"]}" for s, r in systems.items())}. Anotações conferidas '
         'contra os arquivos originais. O controle reproduz as contagens registradas em todos os sistemas.')
    text('<b>Métrica.</b> Principal: F1 0+2, pareamento exclusivo, IoU ≥ 0,50, contagens somadas antes das métricas. '
         'Sensibilidades fixas acordadas em 16/11/2026: IoU ≥ 0,30 e distância entre centros ≤ 10 px.')
    text('<b>Decisão.</b> Por sistema, nos vídeos de seleção: entre a &lt; 1 com F1 acima do controle e sem reduzir '
         'os pequenos localizados, o maior F1; empate mantém o maior a; caso contrário, o controle. Congelado antes do final.')
    text('<b>Exposição.</b> Seleção e final já foram lidos pelo diagnóstico exploratório de 16/11/2026 e por ciclos '
         'anteriores. Os resultados são descritivos; não constituem teste independente.')
    story.append(PageBreak())

    text('Resultado principal: F1 0+2 em IoU ≥ 0,50', 'Heading2')
    fig = Figure(figsize=(10.5, 3.6))
    grouped(fig.subplots(), [NAMES[s] for s in systems],
            {labels[c]: [_individuals(systems[s]['conditions'][c])['f1'] or 0 for s in systems] for c in conditions},
            f'F1 por sistema e condição — {PHASES[phase]}')
    figure(fig, 250)
    rows = [['Sistema', 'Condição', 'TP', 'FP', 'FN', 'Precisão', 'Recall', 'F1', 'Classe 0 loc./GT', 'Classe 2 loc./GT']]
    for s in systems:
        for c in conditions:
            m = _individuals(systems[s]['conditions'][c])
            rows.append([NAMES[s], labels[c], m['tp'], m['fp'], m['fn'], _fmt(m['precisao']), _fmt(m['recall']), _fmt(m['f1']),
                         _coverage(systems[s]['conditions'][c], '0'), _coverage(systems[s]['conditions'][c], '2')])
    table(rows)
    story.append(PageBreak())

    text('Variação por participante', 'Heading2')
    fig = Figure(figsize=(10.5, 5.6))
    panels = fig.subplots(2, 2).ravel()
    for ax, s in zip(panels, systems):
        groups = list(systems[s]['conditions'][conditions[0]]['summary']['by_participant'])
        grouped(ax, groups, {labels[c]: [systems[s]['conditions'][c]['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] or 0
                                         for g in groups] for c in conditions}, NAMES[s], 'F1 0+2', legend=False)
        ax.set_xlabel('Participante')
    figure(fig, 395, shared_legend=panels[0])
    text('Cada grupo de barras é um participante. Ganhos desiguais indicam que a constante de treino se ajusta melhor '
         'a algumas convenções de anotação do que a outras.')
    story.append(PageBreak())

    text('Sensibilidade ao critério de pareamento', 'Heading2')
    text('A calibração altera só o tamanho; o critério de centros quase não muda entre condições e mede a capacidade '
         'de encontrar o indivíduo independentemente da caixa. A diferença entre critérios mede o custo da geometria.')
    fig = Figure(figsize=(10.5, 3.2))
    criteria = [('IoU ≥ 0,50', lambda c: _individuals(c)['f1']),
                ('IoU ≥ 0,30', lambda c: c['sensitivity']['iou_030']['aggregate']['f1']),
                ('centro ≤ 10 px', lambda c: c['sensitivity']['centro_10px']['aggregate']['f1'])]
    axes = fig.subplots(1, 3, sharey=True)
    for ax, (title, getter) in zip(axes, criteria):
        grouped(ax, [NAMES[s].replace(' ', '\n') for s in systems],
                {labels[c]: [getter(systems[s]['conditions'][c]) or 0 for s in systems] for c in conditions}, title, 'F1 0+2',
                legend=False)
        ax.tick_params(axis='x', labelsize=7)
    figure(fig, 215, shared_legend=axes[0])
    rows = [['Sistema', 'Condição', 'F1 IoU ≥ 0,50', 'F1 IoU ≥ 0,30', 'F1 centro ≤ 10 px']]
    for s in systems:
        for c in conditions:
            cond = systems[s]['conditions'][c]
            rows.append([NAMES[s], labels[c]] + [_fmt(getter(cond)) for _, getter in criteria])
    table(rows)
    story.append(PageBreak())

    text('Exemplo visual rastreável', 'Heading2')
    change = {s: (_individuals(r['conditions'][conditions[-1]])['f1'] or 0) - (_individuals(r['conditions'][conditions[0]])['f1'] or 0)
              for s, r in systems.items()}
    example = max(change, key=lambda s: abs(change[s]))
    cards = read(batch / example / 'imagens' / 'manifesto.json')
    first = next(c for c in cards if c['config'] == conditions[0])
    for c in (conditions[0], conditions[-1]):
        card = next(x for x in cards if x['config'] == c and x['participant'] == first['participant'] and x['frame'] == first['frame'])
        text(f'{NAMES[example]}, {labels[c]}, participante {card["participant"]}, quadro {card["frame"]} '
             f'({example}/imagens/{card["src"]}). Anotações à esquerda, detecções à direita.')
        story.append(Image(str(batch / example / 'imagens' / card['src']), width=500, height=500 * 516 / 1280))
        story.append(Spacer(1, 6))
    story.append(PageBreak())

    text('Decisão, limitações e situação', 'Heading2')
    freezes = summary.get('freezes')
    if freezes:
        rows = [['Sistema', 'Escolha congelada', 'Promovida'] + [f'F1 seleção {labels[c]}' for c in conditions]
                + [f'Pequenos {labels[c]}' for c in conditions]]
        for s, f in freezes.items():
            rows.append([NAMES[s], labels[f['winner']], 'sim' if f['promoted'] else 'não']
                        + [_fmt(f['f1'][c]) for c in conditions] + [f['small_located'][c] for c in conditions])
        table(rows)
        text('Congelamento definido somente pelos vídeos de seleção.' if phase == 'selection' else
             'Escolhas congeladas na seleção, antes da leitura deste painel. As demais condições são descritivas.')
    else:
        text('Etapa de imagens: sem decisão. A escolha é feita nos vídeos de seleção.')
    if summary.get('bootstrap'):
        rows = [['Sistema', 'Condição', 'ΔF1 contra controle', 'IC95% exploratório (bootstrap pareado por participante)']]
        for s, intervals in summary['bootstrap'].items():
            base = _individuals(systems[s]['conditions'][conditions[0]])['f1'] or 0
            for c in conditions[1:]:
                interval = intervals[c]['interval_95']
                rows.append([NAMES[s], labels[c] + (' (congelada)' if freezes and freezes[s]['winner'] == c else ''),
                             _fmt((_individuals(systems[s]['conditions'][c])['f1'] or 0) - base),
                             '[' + '; '.join(_fmt(v) for v in interval) + ']' if interval else 'indefinido'])
        table(rows)
        text('Quatro participantes: o intervalo descreve a amostra e não corrige exposição prévia nem seleção adaptativa.')
    text('<b>Limitações.</b> A calibração não recupera indivíduos sem detecção nem remove detecções sem anotação; '
         'a classe 2 depende de poucas identidades (quatro no final). A constante vem de nove participantes de treino e '
         'pode não representar convenções de anotação de outros vídeos. Contagens são ocorrências por quadro, sem rastreamento.')
    text('<b>Situação.</b> Calculado a partir de caixas salvas; PDF gerado por código. Inspeção visual das páginas '
         'registrada em verificacao_pdf.json. A promoção científica cabe ao pesquisador.')
    SimpleDocTemplate(str(batch / 'relatorio.pdf'), pagesize=landscape(A4), leftMargin=36, rightMargin=36,
                      topMargin=30, bottomMargin=30).build(story)
    import pypdfium2
    pages = batch / 'relatorios'
    pages.mkdir(exist_ok=True)
    document = pypdfium2.PdfDocument(str(batch / 'relatorio.pdf'))
    count = len(document)
    for i in range(count):
        document[i].render(scale=1.5).to_pil().save(pages / f'pagina_{i + 1:02}.png')
    document.close()
    from scripts.geometria.executar import digest
    save(batch / 'verificacao_pdf.json', dict(pages=count, sha256=digest(batch / 'relatorio.pdf'), visual_review='pending'))
    links = ''.join(f'<li><a href="{s}/imagens/index.html">{NAMES[s]} — imagens comparativas</a></li>' for s in systems)
    (batch / 'index.html').write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Calibração de geometria</title>'
                                      f'<h1>Calibração de geometria — {PHASES[phase]}</h1><p><a href="relatorio.pdf">Relatório PDF</a></p><ul>{links}</ul></html>',
                                      encoding='utf-8')
    return batch / 'relatorio.pdf'


if __name__ == '__main__':
    print(report(sys.argv[1]))
