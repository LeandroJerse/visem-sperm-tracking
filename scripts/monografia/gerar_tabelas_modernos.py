"""Thesis tables/figure of the modern-detector extension, from the saved synthesis only.

Separate from gerar_tabelas.py so the earlier generator stays untouched. Source:
resultados/modernos/comparacao_modernos/round0/sintese_modernos_round0.json.
"""
from pathlib import Path

from matplotlib.figure import Figure

from scripts.monografia.gerar_tabelas import FIGS, OUT, inteiro, num, read, tabela

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'resultados/modernos/comparacao_modernos/round0/sintese_modernos_round0.json'
LABELS = {'yolo11s': 'YOLO11s (controle)', 'faster_rcnn': 'Faster R-CNN', 'ssdlite_mobilenet': 'SSDLite-MobileNetV3'}
ORDER = ('yolo11s', 'faster_rcnn', 'ssdlite_mobilenet')
FONTE = 'resultados/modernos/comparacao_modernos/round0/sintese_modernos_round0.json'


def paineis(s: dict):
    titles = {'selection_images': 'nas imagens de seleção', 'selection': 'nos vídeos de seleção', 'final': 'nos vídeos finais'}
    for phase, title in titles.items():
        rows = []
        for model in ORDER:
            r = s['metrics'][phase][model]
            mark = '$^{*}$' if model == s['decision']['winner'] and phase == 'selection' else ''
            rows.append([LABELS[model] + mark, num(r['confidence'], 2), inteiro(r['tp']), inteiro(r['fp']), inteiro(r['fn']),
                         num(r['precision']), num(r['recall']), num(r['f1_micro']), num(r['f1_macro']),
                         f"{inteiro(r['class2']['located'])}/{inteiro(r['class2']['annotated'])}"])
        tabela('modernos_' + phase, 'lrrrrrrrrr',
               ['Modelo', 'Conf.', 'TP', 'FP', 'FN', 'Precisão', 'Revocação', 'F1 micro', 'F1 macro', 'Classe 2'], rows,
               f'Detectores modernos {title}: indivíduos (classes 0 e 2), IoU $\\geq$ 0,50, sem calibração geométrica. '
               'F1 micro soma TP/FP/FN; F1 macro é a média por participante; a última coluna traz ocorrências de classe 2 '
               'localizadas. $^{*}$ decisão congelada nos vídeos de seleção.', 'tab:modernos-' + phase.replace('_', '-'), FONTE)


def custo(s: dict):
    bench = read(s['benchmark']) if s.get('benchmark') else None
    if not bench:
        print('AUSENTE benchmark')
        return
    rows = []
    for r in bench['results']:
        training = s['training'].get(r['model'])
        rows.append([LABELS[r['model']], num(r['median_ms'], 1), num(r['p95_ms'], 1), num(r['throughput_fps_batch1'], 1),
                     num(r['peak_cuda_memory_allocated_mb'], 0), num(r['weights_file_mb'], 1), inteiro(r['parameters']),
                     '--' if training is None else num(training['elapsed_hours'], 2)])
    tabela('modernos_custo', 'lrrrrrrr',
           ['Modelo', 'Mediana (ms)', 'p95 (ms)', 'Quadros/s', 'Memória (MB)', 'Pesos (MB)', 'Parâmetros', 'Treino (h)'], rows,
           f"Custo de inferência por quadro (batch 1, fp32, {bench['hardware']['gpu']}), sobre as 60 imagens de seleção, com "
           'pré e pós-processamento e sem leitura de disco. Quadros/s derivam do tempo medido em batch 1 e não são capacidade '
           'máxima. O treino dos novos modelos inclui validação por época; o do YOLO pertence a outro ciclo.',
           'tab:modernos-custo', FONTE + ' e benchmark')


def nove(s: dict):
    for phase, title in (('selection', 'vídeos de seleção'), ('final', 'vídeos finais')):
        rows = [[r['system'], inteiro(r['tp']), inteiro(r['fp']), inteiro(r['fn']), num(r['f1_micro']), num(r['f1_macro']),
                 r['class2'].replace('/', '/')] for r in sorted((x for x in s['nine_systems'] if x['phase'] == phase),
                                                                 key=lambda x: -x['f1_micro'])]
        tabela('nove_sistemas_' + phase, 'lrrrrrr', ['Sistema', 'TP', 'FP', 'FN', 'F1 micro', 'F1 macro', 'Classe 2'], rows,
               f'Nove sistemas nos {title}, ordenados por F1 micro, todos sem calibração geométrica. O YOLO calibrado '
               'aparece apenas na seção de geometria.', 'tab:nove-' + phase, FONTE)


def figura(s: dict):
    fig = Figure(figsize=(7.2, 3.2))
    axes = fig.subplots(1, 2)
    for ax, phase, title in zip(axes, ('selection', 'final'), ('Vídeos de seleção', 'Vídeos finais')):
        participants = sorted(s['metrics'][phase]['yolo11s']['participants'])
        for j, model in enumerate(ORDER):
            ax.bar([i + j * .27 for i in range(len(participants))],
                   [s['metrics'][phase][model]['participants'][g]['f1'] or 0 for g in participants], width=.27,
                   label=LABELS[model])
        ax.set_xticks([i + .27 for i in range(len(participants))], participants)
        ax.set_ylim(0, 1)
        ax.set_title(title)
        ax.set_xlabel('Participante')
        ax.set_ylabel('F1 de indivíduos')
        ax.grid(axis='y', alpha=.25)
    axes[0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(FIGS / 'modernos_participantes.pdf')


def main():
    if not SOURCE.exists():
        print('AUSENTE', SOURCE)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    s = read(SOURCE)
    for step in (paineis, custo, nove, figura):
        step(s)
    print(sorted(p.name for p in OUT.glob('modernos_*.tex')) + sorted(p.name for p in OUT.glob('nove_*.tex')))


if __name__ == '__main__':
    main()
