"""Regenerable round-level PDF for YOLO round1, read from saved panels and training logs."""
import csv
import io
import sys
from pathlib import Path

from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from scripts.analise.avaliacao_temporal import paired_bootstrap
from scripts.modernos.yolo.dataset import digest, read, save
from scripts.modernos.yolo.round1 import CONDITIONS, CONTROL, ROUND0

PHASES = {'selection_images': 'imagens de seleção', 'selection': 'vídeos de seleção', 'final': 'vídeos finais'}
PALETTE = {'r1c01': '#4d5d6c', 'r1c02': '#2a8c82', 'r1c03': '#c8743a'}
LABELS = {'r1c01': 'r1c01 controle (round0)', 'r1c02': 'r1c02 mosaic/escala', 'r1c03': 'r1c03 duas classes'}


def _fmt(value, digits=4):
    return 'indefinido' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def _training(directory: Path) -> dict:
    with open(directory / 'treino/results.csv', encoding='utf-8') as stream:
        rows = [{k.strip(): float(v) for k, v in row.items()} for row in csv.DictReader(stream)]
    best = max(rows, key=lambda r: r['metrics/mAP50-95(B)'])
    return dict(rows=rows, best=best, epochs=len(rows))


def _panel(batch: str) -> dict:
    batch = Path(batch)
    data = dict(batch=batch, summary=read(batch / 'resumo.json'), confidence=read(batch / 'congelamento.json')['confidence'])
    if (batch / 'sensibilidade.json').exists():
        data['sensitivity'] = read(batch / 'sensibilidade.json')
    return data


def collect(index: dict) -> dict:
    """Panels by phase and condition; the control comes from round0 and each condition's saved comparison."""
    ready = {c: e for c, e in index['conditions'].items() if e.get('panels')}
    result = {}
    for phase in PHASES:
        conditions = {c: _panel(e['panels'][phase]) for c, e in ready.items() if phase in e['panels']}
        if not conditions:
            continue
        control = _panel(index['control']['panels'][phase])
        comparison = read(next(iter(conditions.values()))['batch'] / 'comparacao.json')[0]
        if comparison['summary']['aggregate']['por_grupo'] != control['summary']['aggregate']['por_grupo']:
            raise ValueError('saved control comparison differs from the round0 summary')
        control['sensitivity'] = comparison['sensitivity']
        result[phase] = {CONTROL: control, **conditions}
    return result


def report(index_path) -> Path:
    index_path = Path(index_path)
    index, output = read(index_path), index_path.parent
    panels = collect(index)
    styles, story, buffers = getSampleStyleSheet(), [], []

    def text(value, style='Normal'):
        story.extend([Paragraph(value, styles[style]), Spacer(1, 7)])

    def figure(fig, height=260):
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=140)
        buffer.seek(0)
        buffers.append(buffer)
        story.append(Image(buffer, width=740, height=height))

    def table(rows):
        t = Table(rows, repeatRows=1)
        t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), 8), ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfe7ea')),
                               ('ALIGN', (1, 1), (-1, -1), 'RIGHT')]))
        story.extend([t, Spacer(1, 8)])

    def metrics_table(phase):
        rows = [['Condição', 'Confiança', 'TP', 'FP', 'FN', 'Precisão', 'Recall', 'F1 IoU ≥ 0,50', 'F1 IoU ≥ 0,30',
                 'F1 centro ≤ 10 px', 'Classe 0 loc./GT', 'Classe 2 loc./GT']]
        for c, p in panels[phase].items():
            m = p['summary']['aggregate']['por_grupo']['individuos']
            cover = p['summary']['aggregate']['cobertura_por_classe']
            rows.append([LABELS[c], _fmt(p['confidence'], 2), m['tp'], m['fp'], m['fn'], _fmt(m['precisao']), _fmt(m['recall']),
                         _fmt(m['f1']), _fmt(p['sensitivity']['iou_030']['aggregate']['f1']),
                         _fmt(p['sensitivity']['centro_10px']['aggregate']['f1']),
                         f"{cover['0']['localizadas']}/{cover['0']['anotacoes']}", f"{cover['2']['localizadas']}/{cover['2']['anotacoes']}"])
        table(rows)

    def participants_chart(phase):
        fig = Figure(figsize=(10.5, 3.3))
        ax = fig.subplots()
        groups = list(panels[phase][CONTROL]['summary']['by_participant'])
        width = 0.8 / len(panels[phase])
        for i, (c, p) in enumerate(panels[phase].items()):
            values = [p['summary']['by_participant'][g]['por_grupo']['individuos']['f1'] or 0 for g in groups]
            ax.bar([g + i * width for g in range(len(groups))], values, width, label=LABELS[c], color=PALETTE[c])
        ax.set_xticks([g + 0.4 - width / 2 for g in range(len(groups))], groups)
        ax.set_ylim(0, 1)
        ax.set_xlabel('Participante')
        ax.set_ylabel('F1 de indivíduos 0+2')
        ax.set_title(f'F1 por participante — {PHASES[phase]}')
        ax.grid(axis='y', alpha=0.3)
        ax.legend(fontsize=8, loc='upper center', ncol=3, bbox_to_anchor=(0.5, -0.18), frameon=False)
        figure(fig, 235)

    text('YOLO round1 — contrastes delimitados contra o round0', 'Title')
    text('<b>Objetivo.</b> Testar duas hipóteses sobre o YOLO11s de indivíduos (classes 0 e 2 agrupadas), cada uma '
         'com os mesmos participantes, pré-treino, seed e avaliador. r1c02 altera conjuntamente o bloco de aumento de dados; não isola mosaic de escala. r1c03 separa os subtipos e usa NMS independente de classe.')
    for c, spec in CONDITIONS.items():
        status = index['conditions'].get(c, {}).get('status', 'controle, sem treino') if spec['trained'] else 'controle, sem novo treino'
        if status == 'trained_pending_project_selection':
            status = 'concluído; checkpoint disponível'
        change = ', '.join(f'{k}={v}' for k, v in spec['change'].items()) or ('dataset de duas classes' if spec['dataset'] == 'two_classes' else 'nenhuma')
        text(f'<b>{c}</b> — mudança: {change}. Hipótese: {spec["hypothesis"]}. Situação do treino: {status}.')
    text('<b>Dados.</b> Treino nos participantes 11, 15, 19, 21, 22, 23, 35, 36, 60 (1.312 imagens); validação interna em '
         '12, 30, 47 (444); seleção em 13, 29, 52, 54; final em 14, 24, 38, 82. Dados historicamente expostos.')
    text('<b>Métrica e decisão.</b> F1 0+2, pareamento exclusivo, IoU ≥ 0,50; sensibilidades fixas IoU ≥ 0,30 e centro ≤ 10 px. '
         'Confiança de cada condição escolhida nas 60 imagens de seleção. A condição de maior F1 nos vídeos de seleção, '
         'estritamente acima do controle, é promovida; empate mantém o controle. Congelado antes de qualquer inferência final.')
    story.append(PageBreak())

    text('Treinamento', 'Heading2')
    trainings = {CONTROL: _training(ROUND0)}
    trainings.update({c: _training(Path(e['training'])) for c, e in index['conditions'].items() if e.get('weights')})
    fig = Figure(figsize=(10.5, 3.3))
    left, right = fig.subplots(1, 2)
    for c, t in trainings.items():
        epochs = [r['epoch'] for r in t['rows']]
        left.plot(epochs, [r['train/box_loss'] for r in t['rows']], color=PALETTE[c], linestyle='--', label=LABELS[c] + ' treino')
        left.plot(epochs, [r['val/box_loss'] for r in t['rows']], color=PALETTE[c], label=LABELS[c] + ' validação')
        right.plot(epochs, [r['metrics/mAP50(B)'] for r in t['rows']], color=PALETTE[c], label=LABELS[c])
    left.set_title('Perda de caixa (tracejado: treino)')
    right.set_title('mAP50 na validação interna')
    for ax in (left, right):
        ax.set_xlabel('Época')
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6)
    figure(fig, 235)
    rows = [['Condição', 'Épocas', 'Melhor época', 'Precisão', 'Recall', 'mAP50', 'mAP50-95', 'Perda caixa treino (1ª → última)',
             'Perda caixa validação (1ª → última)']]
    for c, t in trainings.items():
        b = t['best']
        rows.append([LABELS[c], t['epochs'], int(b['epoch']), _fmt(b['metrics/precision(B)']), _fmt(b['metrics/recall(B)']),
                     _fmt(b['metrics/mAP50(B)']), _fmt(b['metrics/mAP50-95(B)']),
                     f"{_fmt(t['rows'][0]['train/box_loss'], 2)} → {_fmt(t['rows'][-1]['train/box_loss'], 2)}",
                     f"{_fmt(t['rows'][0]['val/box_loss'], 2)} → {_fmt(t['rows'][-1]['val/box_loss'], 2)}"])
    table(rows)
    text('Métricas da biblioteca na validação interna (12, 30, 47); servem para escolher o checkpoint e não substituem o F1 '
         'do projeto. Em r1c03 as métricas são médias de duas classes e não se comparam diretamente às de classe única.')
    if 'r1c02' in trainings:
        config = read(Path(index['conditions']['r1c02']['training']) / 'plano.json')['config']
        if config['close_mosaic'] and trainings['r1c02']['epochs'] <= config['epochs'] - config['close_mosaic']:
            text('Em r1c02, close_mosaic=10 programa o desligamento nas últimas dez épocas do limite de 300. '
                 'A parada antecipada ocorreu antes desse trecho; o desligamento não foi acionado. '
                 'O contraste efetivamente executado combina mosaic e escala, sem isolar seus efeitos.')
    story.append(PageBreak())

    for phase in ('selection_images', 'selection', 'final'):
        if phase not in panels:
            continue
        text(f'Resultado — {PHASES[phase]}', 'Heading2')
        metrics_table(phase)
        participants_chart(phase)
        if phase == 'selection' and index.get('freeze'):
            f = index['freeze']
            text(f'<b>Decisão do round.</b> Escolha congelada: {LABELS[f["winner"]]}; promovida: {"sim" if f["promoted"] else "não"}. '
                 + 'F1 nos vídeos de seleção: ' + '; '.join(f'{c} {_fmt(v)}' for c, v in f['f1'].items()) + '.')
        if phase == 'final':
            rows = [dict(config_id=c, participant=g, **{k: m['por_grupo']['individuos'][k] for k in ('tp', 'fp', 'fn')})
                    for c, p in panels[phase].items() for g, m in p['summary']['by_participant'].items()]
            intervals = paired_bootstrap(rows, CONTROL)
            base = panels[phase][CONTROL]['summary']['aggregate']['por_grupo']['individuos']['f1']
            table([['Condição', 'ΔF1 contra controle', 'IC95% exploratório (bootstrap pareado, 4 participantes)']] + [
                [LABELS[c] + (' (congelada)' if index.get('freeze') and index['freeze']['winner'] == c else ''),
                 _fmt(p['summary']['aggregate']['por_grupo']['individuos']['f1'] - base),
                 '[' + '; '.join(_fmt(v) for v in intervals[c]['interval_95']) + ']'] for c, p in panels[phase].items() if c != CONTROL])
            text('A escolha congelada representa a decisão tomada na seleção; todas as linhas do painel final são descritivas, pois os dados foram historicamente expostos.')
        story.append(PageBreak())

    text('Classificação 0/2 e exemplos', 'Heading2')
    text('Somente r1c03 prevê os subtipos 0 e 2. Em r1c01/r1c02, o rótulo de saída 0 codifica qualquer indivíduo; '
         'suas matrizes não medem um classificador de subtipos. A cobertura da classe 2 é de localização, '
         'independentemente do subtipo previsto, e deve ser lida separadamente da acurácia condicional aos pares.')
    for phase in panels:
        for c, p in panels[phase].items():
            matrix = p['summary']['aggregate'].get('classificacao_individuos')
            if matrix:
                m = matrix['matriz_confusao']
                text(f'{LABELS[c]}, {PHASES[phase]}: pares anotado→previsto 0→0 {m[0][0]}, 0→2 {m[0][1]}, 2→0 {m[1][0]}, 2→2 {m[1][1]}; '
                     f'acurácia condicional aos pares {_fmt(matrix["acuracia_condicional"])}.')
    last = [p for p in ('final', 'selection', 'selection_images') if p in panels][0]
    for c, p in panels[last].items():
        cards = read(p['batch'] / 'imagens' / 'manifesto.json')
        card = cards[0]
        caption = f'{LABELS[c]}, {PHASES[last]}, participante {card["participant"]}, quadro {card["frame"]} ({p["batch"].name}/imagens/{card["src"]}).'
        story.append(KeepTogether([Paragraph(caption, styles['Normal']), Spacer(1, 7),
                                  Image(str(p['batch'] / 'imagens' / card['src']), width=330, height=330 * 516 / 1280),
                                  Spacer(1, 4)]))
    text('<b>Limitações.</b> Um treino por condição, sem repetição de seed; diferenças pequenas podem ser ruído de treino. '
         'Quatro participantes por painel e dados já expostos: resultados descritivos. Contagens por quadro, sem rastreamento. '
         'YOLO usa pré-treino externo e mais imagens supervisionadas que os híbridos.')
    story.append(PageBreak())
    text('Rastreabilidade e escopo', 'Heading2')
    text('Fonte dos painéis e das tabelas: resultados/modernos/yolo_round1/indice.json. '
         'Cada lote conserva plano, predições, resumo, sensibilidades, congelamento, manifesto de mídia e galeria. '
         'Os planos registram versões das bibliotecas, hashes do código, pesos e entradas.')
    table([['Condição', 'Lote de treinamento', 'SHA-256 dos pesos usados']] +
          [[CONTROL, ROUND0.name, digest(ROUND0 / 'treino/weights/best.pt')]] +
          [[c, Path(e['training']).name, e['weights_sha256']] for c, e in index['conditions'].items() if e.get('weights')])
    if index.get('freeze'):
        text('Decisão: congelamento_round1.json; SHA-256: ' + index['freeze']['sha256'] + '. '
             'Os planos finais vinculam esse hash antes da inferência. Não houve ampliação da grade de parâmetros.')
    text('r1c02 preserva a tentativa interrompida e a retomada em lotes separados. '
         'O CSV reinicia o relógio na retomada; seu último campo de tempo não representa o custo total. '
         'A retomada preserva o critério de parada, sem alegar equivalência bit a bit com uma execução ininterrupta.')
    text('A conferência numérica e a inspeção visual são registradas separadamente no diretório do round. '
         'A geração deste PDF, por si só, não atesta que imagens ou vídeos foram inspecionados.')
    pdf = output / 'relatorio_round1.pdf'
    SimpleDocTemplate(str(pdf), pagesize=landscape(A4), leftMargin=36, rightMargin=36, topMargin=30, bottomMargin=30).build(story)
    pages = output / 'relatorios'
    pages.mkdir(exist_ok=True)
    for old in pages.glob('pagina_*.png'):
        old.unlink()
    try:
        import fitz
        with fitz.open(pdf) as document:
            count = len(document)
            for i, page in enumerate(document):
                page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(pages / f'pagina_{i + 1:02}.png')
    except ImportError:
        import pypdfium2
        document = pypdfium2.PdfDocument(str(pdf))
        count = len(document)
        for i in range(count):
            document[i].render(scale=1.5).to_pil().save(pages / f'pagina_{i + 1:02}.png')
        document.close()
    save(output / 'verificacao_pdf.json', dict(pages=count, sha256=digest(pdf), visual_review='pending'))
    return pdf


if __name__ == '__main__':
    print(report(sys.argv[1]))
