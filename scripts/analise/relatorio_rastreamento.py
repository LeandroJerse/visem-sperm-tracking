"""Regenerable PDF for a tracking batch, read from its saved summary."""
import io
import sys
from pathlib import Path

from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from scripts.temporais.planos import read, save

NAMES = {'yolo': 'YOLO', 'blobs_hibrido': 'Blobs híbrido', 'oraculo': 'Oráculo (anotações)'}
PHASES = {'selection': 'vídeos de seleção', 'final': 'vídeos finais'}
PALETTE = {'yolo': '#2a8c82', 'blobs_hibrido': '#c8743a', 'oraculo': '#4d5d6c'}
DESCRIPTIONS = {
    't01': 'IoU ≥ 0,30, sem movimento, memória 1, confirmação 1',
    't02': 't01 + Kalman de velocidade constante',
    't03': 't02 + memória de 30 quadros',
    't04': 't03 + confirmação após 3 detecções',
    't05': 't03 com centros ≤ 10 px no lugar do IoU',
    't06': 't03 + dois estágios por confiança (alta ≥ 0,50)',
}


def _fmt(value, digits=4):
    return 'indefinido' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def report(batch) -> Path:
    batch = Path(batch)
    plan, summary = read(batch / 'plano.json'), read(batch / 'resumo.json')
    phase, detectors, freezes = summary['phase'], summary['detectors'], summary['freezes']
    styles, story, buffers = getSampleStyleSheet(), [], []

    def text(value, style='Normal'):
        story.extend([Paragraph(value, styles[style]), Spacer(1, 7)])

    def figure(fig, height=250):
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=140)
        buffer.seek(0)
        buffers.append(buffer)
        story.append(Image(buffer, width=740, height=height))

    def table(rows):
        t = Table(rows, repeatRows=1)
        t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5), ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfe7ea')),
                               ('ALIGN', (2, 1), (-1, -1), 'RIGHT')]))
        story.extend([t, Spacer(1, 8)])

    def label(detector, name):
        return name + (' *' if freezes[detector]['winner'] == name else '')

    text(f'Rastreamento multiobjeto — {PHASES[phase]}', 'Title')
    text('<b>Objetivo.</b> Medir quanto da identidade dos indivíduos (classes 0 e 2) é preservada ao longo do vídeo quando '
         'um rastreador por detecção recebe as caixas de detectores já congelados, e separar o limite da detecção do limite '
         'da associação temporal.')
    text('<b>Condições.</b> ' + ' '.join(f'<b>{name}</b>: {DESCRIPTIONS[name]}.' for name in plan['conditions'])
         + ' Parâmetros fixados a priori, sem busca.')
    text('<b>Entradas.</b> YOLO round0 e Blobs híbrido com a calibração de geometria congelada (caixas salvas, sem inferência). '
         'Oráculo: caixas anotadas como detecções; isola a associação e não é candidato. Referência: labels_ftid, classes 0 e 2; '
         f'aglomerados fora da referência, sem região de ignore. Vídeos: {", ".join(summary["participants"])}.')
    text('<b>Métricas.</b> Principal: HOTA com similaridade IoU (média dos limiares 0,05–0,95), com DetA, AssA e LocA. '
         'Em IoU ≥ 0,50: MOTA, IDF1 e trocas de identidade. Sensibilidade fixa: centros ≤ 10 px. Sequências combinadas '
         'somando contagens.')
    text('<b>Decisão.</b> Por detector, maior HOTA combinado nos vídeos de seleção; empate mantém o menor ID. Congelado antes '
         'do final. Condição congelada marcada com *. Dados já expostos nos ciclos de detecção: resultados descritivos.')
    story.append(PageBreak())

    text('Resultado principal (similaridade IoU)', 'Heading2')
    fig = Figure(figsize=(10.5, 2.3))
    ax = fig.subplots()
    names = list(plan['conditions'])
    width = 0.8 / len(detectors)
    for i, (detector, data) in enumerate(detectors.items()):
        values = [data['combined'][n]['iou']['hota']['hota'] if n in data['combined'] else 0 for n in names]
        ax.bar([x + i * width for x in range(len(names))], values, width, label=NAMES[detector], color=PALETTE[detector])
    ax.set_xticks([x + 0.4 - width / 2 for x in range(len(names))], names)
    ax.set_ylim(0, 1)
    ax.set_ylabel('HOTA')
    ax.set_title(f'HOTA por condição e detector — {PHASES[phase]}')
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=8)
    figure(fig, 162)
    rows = [['Detector', 'Condição', 'HOTA', 'DetA', 'AssA', 'LocA', 'MOTA', 'IDF1', 'Trocas de ID', 'Precisão', 'Recall',
             'IDs previstos / anotados']]
    for detector, data in detectors.items():
        for name, metrics in data['combined'].items():
            h, c = metrics['iou']['hota'], metrics['iou']['clear']
            rows.append([NAMES[detector], label(detector, name), _fmt(h['hota']), _fmt(h['det_a']), _fmt(h['ass_a']), _fmt(h['loc_a']),
                         _fmt(c['mota']), _fmt(c['idf1']), c['id_switches'], _fmt(c['precisao']), _fmt(c['recall']),
                         f"{c['predicted_identities']} / {c['truth_identities']}"])
    table(rows)
    story.append(PageBreak())

    text('Sensibilidade (centros ≤ 10 px) e variação por vídeo', 'Heading2')
    rows = [['Detector', 'Condição', 'HOTA centros', 'DetA', 'AssA', 'MOTA centros', 'IDF1 centros', 'Trocas de ID']]
    for detector, data in detectors.items():
        for name, metrics in data['combined'].items():
            h, c = metrics['centro_10px']['hota'], metrics['centro_10px']['clear']
            rows.append([NAMES[detector], label(detector, name), _fmt(h['hota']), _fmt(h['det_a']), _fmt(h['ass_a']),
                         _fmt(c['mota']), _fmt(c['idf1']), c['id_switches']])
    table(rows)
    fig = Figure(figsize=(10.5, 2.1))
    ax = fig.subplots()
    participants = summary['participants']
    width = 0.8 / len(detectors)
    for i, (detector, data) in enumerate(detectors.items()):
        winner = freezes[detector]['winner']
        values = [data['videos'][p]['conditions'][winner]['metrics']['iou']['hota']['hota'] for p in participants]
        ax.bar([x + i * width for x in range(len(participants))], values, width, label=f'{NAMES[detector]} ({winner})', color=PALETTE[detector])
    ax.set_xticks([x + 0.4 - width / 2 for x in range(len(participants))], participants)
    ax.set_ylim(0, 1)
    ax.set_ylabel('HOTA (IoU)')
    ax.set_title('HOTA da condição congelada por participante')
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=7, ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.2), frameon=False)
    figure(fig, 148)
    story.append(PageBreak())

    text('Decisão, limitações e situação', 'Heading2')
    rows = [['Detector', 'Condição congelada'] + [f'HOTA seleção {n}' for n in names]]
    for detector, freeze in freezes.items():
        rows.append([NAMES[detector], freeze['winner']] + [_fmt(freeze['hota'].get(n)) if n in freeze['hota'] else '—' for n in names])
    table(rows)
    text('Congelamento definido somente pelos vídeos de seleção.' if phase == 'selection' else
         'Escolhas congeladas na seleção, antes da leitura deste painel; as demais condições são descritivas.')
    text('<b>Leitura.</b> DetA mede a detecção e AssA a associação; a diferença entre um detector e o oráculo na mesma condição '
         'mostra quanto do HOTA é limitado pela detecção. LocA baixo reflete a divergência de tamanho das caixas já medida na '
         'detecção, e por isso as métricas por centros ficam acima das de IoU.')
    text('<b>Limitações.</b> Quatro vídeos por painel, já usados nos ciclos de detecção. Parâmetros do rastreador fixados a priori, '
         'sem ajuste. O rastreador não interpola quadros sem detecção. Aglomerados não têm região de ignore. As métricas são de '
         'implementação própria, validada por testes sintéticos, sem conferência contra a implementação de referência.')
    text('<b>Situação.</b> Calculado a partir de caixas salvas, sem inferência nem treino; PDF gerado por código.')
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
    from scripts.rastreamento.executar import digest
    save(batch / 'verificacao_pdf.json', dict(pages=count, sha256=digest(batch / 'relatorio.pdf'), visual_review='pending'))
    return batch / 'relatorio.pdf'


if __name__ == '__main__':
    print(report(sys.argv[1]))
