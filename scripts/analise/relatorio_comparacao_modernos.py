"""Comparison of the three modern detectors (YOLO11s control, Faster R-CNN, SSDLite-MobileNetV3).

Reads only saved panels, the cycle freeze, training logs and the benchmark; runs
no inference. Main ranking is uncalibrated; calibrated YOLO values appear in a
separate, labelled section. Micro F1 sums TP/FP/FN; macro F1 averages
participant F1 (undefined participants excluded); coverage of small objects is
class-2 localization; cost comes from the benchmark JSON.
"""
from pathlib import Path

from scripts.modernos.yolo.dataset import ROOT, digest, read, save

PARTICIPANTS = {'selection': {'13', '29', '52', '54'}, 'final': {'14', '24', '38', '82'},
                'selection_images': {'13', '29', '52', '54'}}


def counts(metrics: dict) -> tuple:
    return metrics['tp'], metrics['fp'], metrics['fn']


def reconcile(summary: dict):
    """Participant TP/FP/FN must add up to the aggregate."""
    total = [0, 0, 0]
    for value in summary['by_participant'].values():
        for i, x in enumerate(counts(value['por_grupo']['individuos'])):
            total[i] += x
    if tuple(total) != counts(summary['aggregate']['por_grupo']['individuos']):
        raise ValueError('participant counts do not reconcile with the aggregate')


def f1_from(tp: int, fp: int, fn: int):
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else None


def macro_f1(summary: dict):
    values = [f1_from(*counts(v['por_grupo']['individuos'])) for v in summary['by_participant'].values()]
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def require_participants(summary: dict, expected: set):
    if set(summary['by_participant']) != set(expected):
        raise ValueError('partial panel: participants differ from the planned set')


# ------------------------------------------------------------------ collection

PHASES = {'selection_images': 'imagens de seleção (60)', 'selection': 'vídeos de seleção (5.850 quadros)',
          'final': 'vídeos finais (5.910 quadros)'}
MODELS = ('yolo11s', 'faster_rcnn', 'ssdlite_mobilenet')
LABELS = {'yolo11s': 'YOLO11s (controle)', 'faster_rcnn': 'Faster R-CNN', 'ssdlite_mobilenet': 'SSDLite-MobileNetV3'}
PALETTE = {'yolo11s': '#4d5d6c', 'faster_rcnn': '#2a8c82', 'ssdlite_mobilenet': '#c8743a'}
CYCLE = ROOT / 'resultados/modernos/comparacao_modernos/round0'
YOLO_INDEX = ROOT / 'resultados/modernos/yolo/indice.json'
EVIDENCE = ROOT / 'analise/sintese_global_20261028/evidencias.json'
GEOMETRY = ROOT / 'resultados/geometria_20261116.json'
SEVEN = {'limiarizacao_classico': 'Limiarização clássica', 'limiarizacao_hibrido': 'Limiarização híbrida',
         'blobs_classico': 'Blobs clássico', 'blobs_hibrido': 'Blobs híbrido', 'watershed_classico': 'Watershed clássico',
         'watershed_hibrido': 'Watershed híbrido', 'YOLO': 'YOLO11s'}


def _fmt(value, digits=4):
    return 'indef.' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def _int(value):
    return f'{int(value):,}'.replace(',', '.')


def _panel(batch, model) -> dict:
    batch = Path(batch)
    execution = read(batch / 'execucao.json') if (batch / 'execucao.json').exists() else {}
    if execution.get('status') == 'failed':
        raise ValueError(f'failed panel {batch}')
    freeze = read(batch / 'congelamento.json')
    summary = read(batch / 'resumo.json')
    reconcile(summary)
    return dict(model=model, batch=batch, summary=summary, confidence=freeze['confidence'],
                sensitivity=read(batch / 'sensibilidade.json') if (batch / 'sensibilidade.json').exists() else None,
                frames_at_cap=execution.get('frames_at_detection_cap'),
                predictions=next(batch.glob('predicoes_*.json')) if model != 'yolo11s' else batch / 'predicoes_yolo.json')


def _final_batch(model) -> Path:
    batches = [b for b in sorted((ROOT / 'resultados/modernos' / model / 'round0/r0c01/final').glob('batch__*'))
               if (b / 'execucao.json').exists() and read(b / 'execucao.json')['status'] != 'failed']
    if len(batches) != 1:
        raise ValueError(f'expected exactly one completed final panel for {model}, found {len(batches)}')
    return batches[0]


def collect() -> dict:
    cycle = read(CYCLE / 'congelamento_ciclo.json')
    yolo = {p['phase']: p['batch'] for p in read(YOLO_INDEX)['panels']}
    panels = {phase: {'yolo11s': _panel(yolo[phase], 'yolo11s')} for phase in PHASES}
    for model, entry in cycle['models'].items():
        selection = Path(entry['selection_batch'])
        panels['selection_images'][model] = _panel(_images_batch(selection), model)
        panels['selection'][model] = _panel(selection, model)
        panels['final'][model] = _panel(_final_batch(model), model)
        for phase in ('selection', 'final'):
            control = read(panels[phase][model]['batch'] / 'comparacao.json')[0]
            if control['summary']['aggregate']['por_grupo'] != panels[phase]['yolo11s']['summary']['aggregate']['por_grupo']:
                raise ValueError('saved YOLO comparison differs from the control summary')
            panels[phase]['yolo11s']['sensitivity'] = control['sensitivity']
    for phase, group in panels.items():
        for panel in group.values():
            require_participants(panel['summary'], PARTICIPANTS[phase])
    return dict(cycle=cycle, panels=panels)


def _images_batch(selection: Path) -> Path:
    """The selection_images batch whose freeze file hash is recorded in the selection plan."""
    expected = read(selection / 'plano.json')['freeze_sha256']
    model = read(selection / 'plano.json')['model']
    for batch in sorted((ROOT / 'resultados/modernos' / model / 'round0/r0c01/selection_images').glob('batch__*')):
        if (batch / 'congelamento.json').exists() and digest(batch / 'congelamento.json') == expected:
            return batch
    raise ValueError('selection_images batch of the freeze not found')


# ------------------------------------------------------------------ derived numbers

def metric_row(panel: dict) -> dict:
    aggregate = panel['summary']['aggregate']
    m = aggregate['por_grupo']['individuos']
    cover = aggregate['cobertura_por_classe']
    sensitivity = panel.get('sensitivity') or {}
    return dict(model=panel['model'], confidence=panel['confidence'], tp=m['tp'], fp=m['fp'], fn=m['fn'],
                precision=m['precisao'], recall=m['recall'], f1_micro=m['f1'], f1_macro=macro_f1(panel['summary']),
                class0=dict(located=cover['0']['localizadas'], annotated=cover['0']['anotacoes'], recall=cover['0']['recall']),
                class2=dict(located=cover['2']['localizadas'], annotated=cover['2']['anotacoes'], recall=cover['2']['recall']),
                clusters=aggregate['por_grupo']['aglomerados'],
                f1_iou030=(sensitivity.get('iou_030') or {}).get('aggregate', {}).get('f1'),
                f1_centre10=(sensitivity.get('centro_10px') or {}).get('aggregate', {}).get('f1'),
                frames=aggregate['quantidade_quadros'], frames_at_detection_cap=panel.get('frames_at_cap'),
                participants={g: dict(tp=v['por_grupo']['individuos']['tp'], fp=v['por_grupo']['individuos']['fp'],
                                      fn=v['por_grupo']['individuos']['fn'], f1=v['por_grupo']['individuos']['f1'],
                                      class2_located=v['cobertura_por_classe']['2']['localizadas'],
                                      class2_annotated=v['cobertura_por_classe']['2']['anotacoes'])
                              for g, v in panel['summary']['by_participant'].items()})


def bootstrap(phase_panels: dict) -> dict:
    from scripts.analise.avaliacao_temporal import paired_bootstrap
    rows = []
    for model, panel in phase_panels.items():
        for group, value in panel['summary']['by_participant'].items():
            rows.append(dict(config_id=model, participant=group, **value['por_grupo']['individuos']))
    result = paired_bootstrap(rows, 'yolo11s', seed=42)
    result.pop('yolo11s', None)
    return result


def training_history(cycle: dict) -> dict:
    history = {}
    for model, entry in cycle['models'].items():
        directory = Path(read(Path(entry['selection_batch']) / 'plano.json')['training'])
        epochs = read(directory / 'metricas_epocas.json')
        execution = read(directory / 'execucao.json')
        effective = read(directory / 'plano_efetivo.json')
        history[model] = dict(directory=str(directory), epochs=len(epochs), best_epoch=execution['state']['best_epoch'],
                              best_validation_f1=execution['state']['best_f1'],
                              best_validation_confidence=execution['state']['best_confidence'],
                              stop_reason=execution['stop_reason'], elapsed_hours=execution['state']['elapsed_seconds'] / 3600,
                              resumes=execution['resumes'], failures=execution['failures'],
                              parameters_total=effective['parameters_total'], parameters_trainable=effective['parameters_trainable'],
                              curve=[dict(epoch=e['epoch'], loss=e['train']['losses']['loss'], f1=e['best_of_grid']['f1'],
                                          confidence=e['best_of_grid']['confidence'], seconds=e['epoch_seconds'],
                                          lr=e['lr_start'], cap=e['frames_at_detection_cap']) for e in epochs])
    return history


def latest_benchmark():
    files = sorted(CYCLE.glob('benchmark_*.json'))
    return (read(files[-1]), files[-1]) if files else (None, None)


def nine_systems(panels: dict) -> list:
    """Seven historical systems (uncalibrated frozen choices) + two new models, per video panel."""
    evidence = read(EVIDENCE)
    rows = []
    for phase in ('selection', 'final'):
        for key, label in SEVEN.items():
            r = next(x for x in evidence['rows'] if x['phase'] == phase and x['key'] == key)
            rows.append(dict(phase=phase, system=label, source='sintese_global_20261028', calibrated=False,
                             tp=r['metric']['tp'], fp=r['metric']['fp'], fn=r['metric']['fn'], f1_micro=r['metric']['f1'],
                             f1_macro=r['macro_f1'], class2=f"{r['coverage']['2']['localizadas']}/{r['coverage']['2']['anotacoes']}"))
            if key == 'YOLO':
                own = panels[phase]['yolo11s']['summary']['aggregate']['por_grupo']['individuos']
                if (own['tp'], own['fp'], own['fn']) != (r['metric']['tp'], r['metric']['fp'], r['metric']['fn']):
                    raise ValueError('YOLO in the global synthesis differs from the control panel')
        for model in ('faster_rcnn', 'ssdlite_mobilenet'):
            m = metric_row(panels[phase][model])
            rows.append(dict(phase=phase, system=LABELS[model], source='round0 deste ciclo', calibrated=False, tp=m['tp'],
                             fp=m['fp'], fn=m['fn'], f1_micro=m['f1_micro'], f1_macro=m['f1_macro'],
                             class2=f"{m['class2']['located']}/{m['class2']['annotated']}"))
    return rows


def calibrated_yolo() -> dict:
    """Separate section only: YOLO with the frozen geometric calibration (a=0,5)."""
    index = read(GEOMETRY)
    winner = index['freezes']['systems']['yolo']['winner']
    result = {}
    for phase in ('selection', 'final'):
        summary = read(Path(index['panels'][phase]) / 'resumo.json')['systems']['yolo']['conditions'][winner]['summary']
        m = summary['aggregate']['por_grupo']['individuos']
        result[phase] = dict(alpha=winner, tp=m['tp'], fp=m['fp'], fn=m['fn'], f1_micro=m['f1'], f1_macro=macro_f1(summary),
                             class2=summary['aggregate']['cobertura_por_classe']['2']['localizadas'])
    return result


# ------------------------------------------------------------------ gallery

def gallery(panels: dict, output: Path) -> dict:
    """Saved predictions + saved target pixels -> comparison images grouped by phase/participant/frame."""
    import html
    import json

    import cv2
    import numpy as np

    from scripts.analise.imagens_temporais import comparison
    folder = output / 'galeria'
    cards = []
    for phase, group in panels.items():
        for model, panel in group.items():
            for row in read(panel['predictions']):
                if row.get('visual_sample') is False or not row.get('image_path'):
                    continue
                source = cv2.imdecode(np.fromfile(row['image_path'], dtype=np.uint8), cv2.IMREAD_COLOR)
                if source is None:
                    raise ValueError('missing saved target pixels: ' + row['image_path'])
                relative = Path(phase) / model / (row['id'].replace(':', '_') + '.png')
                destination = folder / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                label = f'{LABELS[model]} | conf {panel["confidence"]} | individuos sem subtipo'
                ok, encoded = cv2.imencode('.png', comparison(source, dict(row, label_semantics='individual_only'), label))
                if not ok:
                    raise ValueError('image write failed')
                encoded.tofile(destination)
                cards.append(dict(phase=phase, model=model, participant=str(row['participant']), frame=row['frame_index'],
                                  src=relative.as_posix()))
    payload = json.dumps(cards).replace('<', '\u003c')
    names = json.dumps({**PHASES, **LABELS}, ensure_ascii=False)
    page = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Modernos round0 — galeria</title>
<style>body{font:15px system-ui;margin:24px;background:#f1f5f7;color:#163947}select{padding:8px;margin:6px}
img{max-width:100%;background:white;display:block}section{margin:18px 0;padding:10px;background:white}h3{margin:4px 0}</style>
<h1>YOLO11s, Faster R-CNN e SSDLite — anotações à esquerda, detecções à direita</h1>
<p>Anotações: 0 verde (normal), 1 vermelho (aglomerado, não é alvo), 2 azul (pequeno). Detecções: verde = indivíduo 0/2 sem
subtipo (os três detectores são de classe única). Confiança congelada de cada modelo. Imagens geradas das predições salvas.
Fases distintas: imagens de seleção, vídeos de seleção (quadros a cada 100) e vídeos finais (quadros a cada 100).</p>
Fase <select id="phase"></select> Participante <select id="participant"></select> Quadro <select id="frame"></select>
Modelo <select id="model"></select><div id="cards"></div>
<script>const data=PAYLOAD,names=NAMES;
for(const key of ['phase','participant','frame','model']){const el=document.getElementById(key);el.add(new Option('Todos',''));
[...new Set(data.map(x=>String(x[key])))].sort((a,b)=>isNaN(a)?a.localeCompare(b):a-b).forEach(x=>el.add(new Option(names[x]||x,x)));el.onchange=show;}
document.getElementById('phase').value='final';
function show(){const f=k=>document.getElementById(k).value;const found=data.filter(x=>['phase','participant','frame','model'].every(k=>!f(k)||String(x[k])===f(k)));
const groups={};found.forEach(x=>{const k=x.phase+'|'+x.participant+'|'+x.frame;(groups[k]=groups[k]||[]).push(x)});
document.getElementById('cards').innerHTML=Object.entries(groups).slice(0,40).map(([k,xs])=>`<section><h3>${names[xs[0].phase]} | participante ${xs[0].participant} | quadro ${xs[0].frame}</h3>`+
xs.map(x=>`<p>${names[x.model]}</p><img loading="lazy" src="${x.src}">`).join('')+'</section>').join('')+(Object.keys(groups).length>40?'<p>Mostrando 40 grupos; filtre para ver os demais.</p>':'')}
show();</script>'''.replace('PAYLOAD', payload).replace('NAMES', names)
    (folder / 'index.html').write_text(page, encoding='utf-8')
    save(folder / 'manifesto.json', cards)
    return dict(path=str(folder / 'index.html'), images=len(cards))


# ------------------------------------------------------------------ PDF

def report(output: Path = CYCLE, visual_inspection: dict = None) -> Path:
    """Synthesis JSON, combined gallery and the PDF; regenerable from saved outputs only."""
    import io

    import cv2
    import numpy as np
    from matplotlib.figure import Figure
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    data = collect()
    cycle, panels = data['cycle'], data['panels']
    rows = {phase: {m: metric_row(p) for m, p in group.items()} for phase, group in panels.items()}
    boot = {phase: bootstrap(panels[phase]) for phase in ('selection', 'final')}
    history = training_history(cycle)
    bench, bench_path = latest_benchmark()
    nine = nine_systems(panels)
    calibrated = calibrated_yolo()
    galleries = gallery(panels, output)
    videos = {m: [v for phase in ('selection', 'final') for v in read(panels[phase][m]['batch'] / 'midias.json')]
              for m in ('faster_rcnn', 'ssdlite_mobilenet')}
    synthesis = dict(cycle_freeze=str(CYCLE / 'congelamento_ciclo.json'),
                     cycle_freeze_sha256=digest(CYCLE / 'congelamento_ciclo.json'),
                     decision={k: cycle[k] for k in ('winner', 'promoted', 'f1', 'rule')}, metrics=rows, bootstrap=boot,
                     training=history, benchmark=str(bench_path) if bench_path else None, nine_systems=nine,
                     calibrated_yolo_separate=calibrated, gallery=galleries, videos=videos,
                     batches={phase: {m: str(p['batch']) for m, p in group.items()} for phase, group in panels.items()},
                     visual_inspection=visual_inspection, historically_exposed=True,
                     notes=['F1 micro soma TP/FP/FN; F1 macro e media dos F1 por participante.',
                            'Cobertura da classe 2 e recall de localizacao de ocorrencias por quadro, nao F1 de subtipo.',
                            'YOLO calibrado fica fora do ranking principal.'])
    save(output / 'sintese_modernos_round0.json', synthesis)

    styles, story, buffers = getSampleStyleSheet(), [], []

    def text(value, style='Normal'):
        story.extend([Paragraph(value, styles[style]), Spacer(1, 6)])

    def figure(fig, height=250, width=740):
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=140)
        buffer.seek(0)
        buffers.append(buffer)
        story.append(Image(buffer, width=width, height=height))

    def table(content, widths=None):
        t = Table(content, repeatRows=1, colWidths=widths)
        t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), 7.5), ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dfe7ea')),
                               ('ALIGN', (1, 1), (-1, -1), 'RIGHT')]))
        story.extend([t, Spacer(1, 8)])

    winner = LABELS[cycle['winner']]
    text('Modernos round0 — YOLO11s, Faster R-CNN e SSDLite-MobileNetV3', 'Title')
    text('<b>Objetivo.</b> Comparar, sob o mesmo avaliador de indivíduos (classes 0 e 2 agrupadas, IoU ≥ 0,50, pareamento '
         'exclusivo), dois detectores Torchvision novos ao YOLO11s congelado (r1c01, sem retreino e sem calibração geométrica). '
         'Comparação entre sistemas completos: pré-treinos, resoluções e receitas diferem; não é ablação de arquitetura.')
    text('<b>Dados.</b> Treino 11, 15, 19, 21, 22, 23, 35, 36, 60 (1.312 quadros); validação interna 12, 30, 47 (444); seleção '
         '13, 29, 52, 54 (60 imagens e 5.850 quadros); final 14, 24, 38, 82 (5.910 quadros). Mesmos quadros do controle YOLO '
         '(manifesto 304f26…). Todos os dados têm exposição histórica: o final é descritivo, não teste independente.')
    text('<b>Receita comum (plano aprovado).</b> Pesos COCO oficiais, cabeça de 2 classes (fundo + indivíduo), SGD lr 0,005, '
         'momentum 0,9, weight decay 0,0005, batch 4, até 100 épocas, taxa ×0,1 nas épocas 60/80, paciência 20, seed 42, '
         'flip horizontal 0,5, warm-up linear na época 0 (default oficial), fp32, teto de 12 h. Checkpoint pelo maior F1 '
         'micro na validação interna sobre a grade fixa de confiança — critério diferente do YOLO (mAP da biblioteca).')
    text('<b>Entradas.</b> Faster R-CNN: transform oficial 640×480 → 1066×800, 3 camadas treináveis do backbone. '
         'SSDLite: 320×320 sem preservar proporção, backbone inteiro treinável. Pós-processamento: piso de score 0,01 e até '
         '300 detecções por imagem nos dois (defaults alterados apenas para não cortar a grade nem quadros densos).')
    text('<b>Decisão congelada antes do final.</b> Confiança de cada modelo escolhida nas 60 imagens de seleção (maior F1; '
         'empate → maior confiança). Nos vídeos de seleção, maior F1 micro é candidato; empate com YOLO mantém o controle. '
         f'Resultado: <b>{winner}</b> ({"promovido" if cycle["promoted"] else "controle mantido"}). Final avaliado uma vez.')
    story.append(PageBreak())

    text('Treinamento (validação interna)', 'Heading2')
    fig = Figure(figsize=(10.5, 3.3))
    left, right = fig.subplots(1, 2)
    for model, h in history.items():
        epochs = [c['epoch'] for c in h['curve']]
        left.plot(epochs, [c['loss'] for c in h['curve']], color=PALETTE[model], label=LABELS[model])
        right.plot(epochs, [c['f1'] for c in h['curve']], color=PALETTE[model], label=LABELS[model])
        right.axvline(h['best_epoch'], color=PALETTE[model], linestyle=':', linewidth=1)
    left.set_title('Perda total de treino (média por época)')
    left.set_yscale('log')
    right.set_title('Melhor F1 da grade na validação interna (pontilhado: época escolhida)')
    right.set_ylim(0, 1)
    for ax in (left, right):
        ax.set_xlabel('Época')
        ax.grid(alpha=.3)
        ax.legend(fontsize=8)
    figure(fig, 235)
    table([['Modelo', 'Épocas', 'Melhor época', 'F1 val.', 'Conf. val.', 'Parada', 'Horas', 'Parâm. (treináveis)',
            'Retomadas', 'Falhas']] +
          [[LABELS[m], h['epochs'], h['best_epoch'], _fmt(h['best_validation_f1']), _fmt(h['best_validation_confidence'], 2),
            h['stop_reason'], _fmt(h['elapsed_hours'], 2), f"{_int(h['parameters_total'])} ({_int(h['parameters_trainable'])})",
            len(h['resumes']), len(h['failures'])] for m, h in history.items()])
    text('O F1 de validação orienta só checkpoint e parada. A confiança da seleção é escolhida separadamente nas 60 imagens.')
    story.append(PageBreak())

    text('Escolha de confiança — 60 imagens de seleção', 'Heading2')
    fig = Figure(figsize=(10.5, 3.2))
    ax = fig.subplots()
    for model in ('faster_rcnn', 'ssdlite_mobilenet'):
        trials = read(panels['selection_images'][model]['batch'] / 'busca_confianca.json')
        ax.plot([t['confidence'] for t in trials],
                [t['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for t in trials],
                marker='o', color=PALETTE[model], label=LABELS[model])
        ax.axvline(panels['selection_images'][model]['confidence'], color=PALETTE[model], linestyle=':')
    ax.axhline(rows['selection_images']['yolo11s']['f1_micro'], color=PALETTE['yolo11s'], linestyle='--',
               label=f"YOLO11s (conf. {panels['selection_images']['yolo11s']['confidence']}, histórico)")
    ax.set_xlabel('Confiança mínima')
    ax.set_ylabel('F1 micro de indivíduos')
    ax.set_ylim(0, 1)
    ax.grid(alpha=.3)
    ax.legend(fontsize=8)
    figure(fig, 230)

    def metrics_table(phase):
        content = [['Modelo', 'Conf.', 'TP', 'FP', 'FN', 'Precisão', 'Revocação', 'F1 micro', 'F1 macro', 'F1 IoU≥0,30',
                    'F1 centro≤10px', 'Classe 0 loc./GT', 'Classe 2 loc./GT', 'Quadros no teto']]
        for model, r in rows[phase].items():
            content.append([LABELS[model], _fmt(r['confidence'], 2), _int(r['tp']), _int(r['fp']), _int(r['fn']),
                            _fmt(r['precision']), _fmt(r['recall']), _fmt(r['f1_micro']), _fmt(r['f1_macro']),
                            _fmt(r['f1_iou030']), _fmt(r['f1_centre10']),
                            f"{_int(r['class0']['located'])}/{_int(r['class0']['annotated'])}",
                            f"{_int(r['class2']['located'])}/{_int(r['class2']['annotated'])}",
                            '—' if r['frames_at_detection_cap'] is None else r['frames_at_detection_cap']])
        table(content)

    metrics_table('selection_images')
    text('Sensibilidades (IoU ≥ 0,30, centro ≤ 10 px) só nos vídeos. "Quadros no teto": quadros com 300 detecções antes do '
         'filtro de confiança (— para o YOLO, que usa outro limite).')
    story.append(PageBreak())
    for phase in ('selection', 'final'):
        text(f'Resultado — {PHASES[phase]}' + (' (avaliado uma vez após o congelamento)' if phase == 'final' else ''), 'Heading2')
        metrics_table(phase)
        fig = Figure(figsize=(10.5, 3.0))
        a1, a2 = fig.subplots(1, 2)
        groups = sorted(PARTICIPANTS[phase])
        width = .27
        for i, model in enumerate(MODELS):
            a1.bar([g + i * width for g in range(len(groups))],
                   [rows[phase][model]['participants'][x]['f1'] or 0 for x in groups], width, color=PALETTE[model],
                   label=LABELS[model])
            cover = [rows[phase][model]['participants'][x] for x in groups]
            a2.bar([g + i * width for g in range(len(groups))],
                   [c['class2_located'] / c['class2_annotated'] if c['class2_annotated'] else 0 for c in cover],
                   width, color=PALETTE[model], label=LABELS[model])
        for ax, title in ((a1, 'F1 micro por participante'),
                          (a2, 'Cobertura da classe 2 por participante (0 também quando não há anotação)')):
            ax.set_xticks([g + width for g in range(len(groups))], groups)
            ax.set_ylim(0, 1)
            ax.set_xlabel('Participante')
            ax.set_title(title, fontsize=9)
            ax.grid(axis='y', alpha=.3)
        a1.legend(fontsize=7)
        figure(fig, 215)
        content = [['Modelo − YOLO', 'ΔF1 micro', 'IC 95% bootstrap pareado por participante', 'Réplicas válidas']]
        for model, b in boot[phase].items():
            delta = rows[phase][model]['f1_micro'] - rows[phase]['yolo11s']['f1_micro']
            interval = b['interval_95']
            content.append([LABELS[model], _fmt(delta),
                            'indef.' if interval is None else f'[{_fmt(interval[0])}; {_fmt(interval[1])}]',
                            b['valid_replicates']])
        table(content)
        text('Bootstrap exploratório: 2.000 réplicas, seed 42, quatro participantes reamostrados com contagens somadas. '
             'Não estabelece superioridade universal; uma seed de treino não mede variância entre treinos.')
        story.append(PageBreak())

    text('Custo computacional', 'Heading2')
    if bench:
        content = [['Modelo', 'Conf.', 'Mediana (ms)', 'p95 (ms)', 'Throughput batch 1 (q/s)', 'Memória CUDA pico (MB)',
                    'Pesos (MB)', 'Parâmetros', 'Treino (h)']]
        for r in bench['results']:
            hours = history[r['model']]['elapsed_hours'] if r['model'] in history else None
            content.append([LABELS[r['model']], _fmt(r['confidence'], 2), _fmt(r['median_ms'], 1), _fmt(r['p95_ms'], 1),
                            _fmt(r['throughput_fps_batch1'], 1), _fmt(r['peak_cuda_memory_allocated_mb'], 0),
                            _fmt(r['weights_file_mb'], 1), _int(r['parameters']),
                            'outro ciclo' if hours is None else _fmt(hours, 2)])
        table(content)
        text(f"Protocolo: {bench['protocol']['boundary']}. {bench['protocol']['warmup']} aquecimentos, "
             f"{bench['protocol']['repetitions']} repetições × 60 imagens, batch 1, fp32. GPU {bench['hardware']['gpu']}, "
             f"CUDA {bench['hardware']['cuda']}. {bench['protocol']['throughput_note']}. "
             f"{bench['protocol']['environment_note']}. O tempo de treino dos novos modelos inclui validação por época; "
             'o YOLO foi treinado em ciclo anterior com outra receita e não entra nessa coluna.')
    else:
        text('Benchmark ainda não executado: custo pendente, nenhum valor estimado.')
    story.append(PageBreak())

    text('Comparativo dos nove sistemas (sem calibração geométrica)', 'Heading2')
    for phase in ('selection', 'final'):
        content = [['Sistema', 'TP', 'FP', 'FN', 'F1 micro', 'F1 macro', 'Classe 2 loc./GT', 'Origem']]
        for r in sorted([x for x in nine if x['phase'] == phase], key=lambda x: -x['f1_micro']):
            content.append([r['system'], _int(r['tp']), _int(r['fp']), _int(r['fn']), _fmt(r['f1_micro']),
                            _fmt(r['f1_macro']), r['class2'], r['source']])
        text(PHASES[phase], 'Heading4')
        table(content)
    text('<b>Seção separada — YOLO11s com calibração geométrica congelada (a = 0,5).</b> Não entra no ranking acima: '
         f"seleção F1 {_fmt(calibrated['selection']['f1_micro'])} (macro {_fmt(calibrated['selection']['f1_macro'])}); "
         f"final F1 {_fmt(calibrated['final']['f1_micro'])} (macro {_fmt(calibrated['final']['f1_macro'])}). "
         'Os novos modelos não receberam calibração; compará-los com o YOLO calibrado misturaria pós-processamentos.')
    story.append(PageBreak())

    text('Exemplos visuais rastreáveis', 'Heading2')
    text('Regra de escolha, fixada no código antes de gerar as imagens: em cada participante final, o quadro amostral '
         '(múltiplo de 100 ou último) com mais indivíduos anotados; empate escolhe o menor índice. Anotações à esquerda, '
         'detecções à direita; os três detectores não distinguem subtipo.')
    story.append(PageBreak())
    yolo_rows = [r for r in read(panels['final']['yolo11s']['predictions']) if r.get('visual_sample')]
    for participant in sorted(PARTICIPANTS['final']):
        candidates = [r for r in yolo_rows if str(r['participant']) == participant]
        chosen = max(candidates, key=lambda r: (sum(1 for a in r['annotations'] if a[0] in (0, 2)), -r['frame_index']))
        text(f'Participante {participant}, quadro {chosen["frame_index"]} — de cima para baixo: '
             + ', '.join(LABELS[m] for m in MODELS), 'Heading4')
        for model in MODELS:
            path = output / 'galeria' / 'final' / model / (chosen['id'].replace(':', '_') + '.png')
            image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
            buffer = io.BytesIO(cv2.imencode('.png', image)[1].tobytes())
            buffers.append(buffer)
            story.append(Image(buffer, width=400, height=400 * image.shape[0] / image.shape[1]))
        story.append(PageBreak())

    text('Interpretação, limitações e situação', 'Heading2')
    final = rows['final']
    best_final = max(('faster_rcnn', 'ssdlite_mobilenet'), key=lambda m: final[m]['f1_micro'])
    text('<b>Seleção (decisão).</b> F1 micro: ' + '; '.join(f"{LABELS[m]} {_fmt(cycle['f1'][m])}" for m in MODELS)
         + f'. Decisão congelada: {winner}.')
    text('<b>Final (descritivo).</b> ' + '; '.join(
        f"{LABELS[m]} F1 micro {_fmt(final[m]['f1_micro'])}, macro {_fmt(final[m]['f1_macro'])}, classe 2 "
        f"{final[m]['class2']['located']}/{final[m]['class2']['annotated']}" for m in MODELS)
        + f'. Entre os novos, maior F1 final: {LABELS[best_final]}. O ranking final não substitui a escolha da seleção.')
    if visual_inspection:
        text('<b>Inspeção visual.</b> ' + visual_inspection.get('summary', ''))
    text('<b>Limitações.</b> Exposição histórica de seleção e final; uma execução por modelo (sem variância entre treinos); '
         'receita comum que pode favorecer um modelo; checkpoint por F1 de validação, diferente do critério do YOLO; '
         'quatro participantes por painel; benchmark em GPU de desktop não isolada; contagens são ocorrências por quadro, '
         'não indivíduos únicos; cobertura de classe 2 não é F1 de subtipo; sem rastreamento neste ciclo.')
    text('<b>Situação.</b> Implementado, testado, executado e conferido tecnicamente. O aceite acadêmico depende do '
         'pesquisador e do orientador. Nenhum novo round é aberto automaticamente.')

    pdf = output / 'relatorio_modernos_round0.pdf'
    SimpleDocTemplate(str(pdf), pagesize=landscape(A4), leftMargin=36, rightMargin=36, topMargin=30, bottomMargin=30,
                      title='Modernos round0').build(story)
    return pdf


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspection', type=Path, help='JSON with the documented visual inspection')
    args = parser.parse_args()
    inspection = json.loads(args.inspection.read_text(encoding='utf-8')) if args.inspection else None
    print(report(visual_inspection=inspection))
