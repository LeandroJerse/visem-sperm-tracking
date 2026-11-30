"""Tables and figures of the fair comparison (nested participant cross-validation) for the thesis.

Reads only saved results; no experiment is run. Sources:
  resultados/comparacao_justa/round0/sintese.json          (consolidar.py: detection, bootstrap, tracking)
  resultados/comparacao_justa/round0/custo/*.json          (custo.py)
  resultados/comparacao_justa/round0/teste_sementes/...    (sementes.py) + the main fold-1 raw track
A missing source skips its tables and is reported, never filled in.
`--sintese PATH --saida DIR` renders a provisional synthesis elsewhere (drafting only; never into monografia/).

  .venv/Scripts/python.exe -m scripts.monografia.gerar_tabelas_comparacao_justa
"""
import argparse
import json
from pathlib import Path

from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[2]
ROUND = ROOT / 'resultados/comparacao_justa/round0'
OUT = ROOT / 'monografia/tabelas'
FIGS = ROOT / 'monografia/figs'
NOMES = {'limiar_classico': 'Limiarização clássica', 'limiar_hibrido': 'Limiarização híbrida',
         'blobs_classico': 'Blobs clássico', 'blobs_hibrido': 'Blobs híbrido',
         'watershed_classico': 'Watershed clássico', 'watershed_hibrido': 'Watershed híbrido',
         'yolo11s': 'YOLO11s', 'faster_rcnn': 'Faster R-CNN', 'ssdlite_mobilenet': 'SSDLite-MobileNetV3'}
FAMILIAS = {'limiar_classico': 'Clássica', 'blobs_classico': 'Clássica', 'watershed_classico': 'Clássica',
            'limiar_hibrido': 'Híbrida', 'blobs_hibrido': 'Híbrida', 'watershed_hibrido': 'Híbrida',
            'yolo11s': 'Profunda', 'faster_rcnn': 'Profunda', 'ssdlite_mobilenet': 'Profunda'}
REDES = ('yolo11s', 'faster_rcnn', 'ssdlite_mobilenet')
GERADOR = 'scripts/monografia/gerar_tabelas_comparacao_justa.py'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def num(value, digits=3):
    if value is None:
        return '--'
    text = f'{value:.{digits}f}'.replace('.', ',')
    return '$-$' + text[1:] if text.startswith('-') else text


def inteiro(value):
    return f'{int(value):,}'.replace(',', '.')


def intervalo(ci):
    return '--' if ci is None else f'[{num(ci[0])}; {num(ci[1])}]'


def ajuste(setting: dict) -> str:
    """Compact stage-2 choice: k, alpha and threshold (when the system has a score)."""
    text = f"k{setting['k']}, a={num(setting['alpha'], 1)}"
    return text if setting.get('threshold') is None else text + f", {num(setting['threshold'], 2)}"


class Escritor:
    def __init__(self, saida: Path, fonte: str):
        self.saida, self.fonte = saida, fonte
        saida.mkdir(parents=True, exist_ok=True)

    def tabela(self, nome, colunas, cabecalho, linhas, legenda, rotulo, nota=None):
        corpo = '\n'.join('    ' + ' & '.join(str(c) for c in linha) + r' \\' for linha in linhas)
        fonte = 'Elaborada pelo autor.' + (f' {nota}' if nota else '')
        texto = (f'% Gerado por {GERADOR} a partir de {self.fonte}. Nao editar a mao.\n'
                 '\\begin{table}[H]\n  \\centering\n  \\caption{' + legenda + '}\n  \\label{' + rotulo + '}\n'
                 '  \\small\n  \\begin{adjustbox}{max width=\\textwidth}\n  \\begin{tabular}{' + colunas + '}\n    \\toprule\n    '
                 + ' & '.join(cabecalho) + ' \\\\\n    \\midrule\n' + corpo + '\n    \\bottomrule\n  \\end{tabular}\n'
                 '  \\end{adjustbox}\n  \\fonte{' + fonte + '}\n\\end{table}\n')
        (self.saida / f'{nome}.tex').write_text(texto, encoding='utf-8')
        print('tabela', nome)


def ordem(results: dict, track: str = 'pipeline') -> list:
    return sorted(results, key=lambda s: -(results[s][track]['f1'] or 0))


def deteccao(w: Escritor, synthesis: dict):
    results, boot = synthesis['results'], synthesis['bootstrap']
    linhas = []
    for s in ordem(results):
        b, p = results[s]['bruta'], results[s]['pipeline']
        c2 = p['coverage']['2']
        linhas.append([NOMES[s], num(b['f1']), intervalo(boot['bruta']['f1_ci95'].get(s)), num(p['f1']),
                       intervalo(boot['pipeline']['f1_ci95'].get(s)), num(p['macro_f1']), num(p['precision']),
                       num(p['recall']), f"{inteiro(c2['localizadas'])}/{inteiro(c2['anotacoes'])}"])
    w.tabela('cj_deteccao', 'lrrrrrrrr',
             ['Sistema', 'F1 bruta', 'IC 95\\% bruta', 'F1 \\textit{pipeline}', 'IC 95\\% \\textit{pipeline}',
              'F1 macro', 'Precisão', 'Revocação', 'Classe 2'], linhas,
             'Comparação principal: F1 micro de indivíduos dos nove sistemas nos 20 participantes de teste da validação '
             'cruzada aninhada, nas trilhas bruta e \\textit{pipeline}, ordenados pela trilha \\textit{pipeline}. F1 macro, '
             'precisão, revocação e classe 2 (ocorrências localizadas/anotadas) referem-se à trilha \\textit{pipeline}.',
             'tab:cj-deteccao', 'Intervalos por \\textit{bootstrap} pareado por participante (2.000 réplicas), descritivos.')
    linhas = []
    for s in ordem(results):
        p = results[s]['pipeline']
        linhas.append([NOMES[s], inteiro(p['tp']), inteiro(p['fp']), inteiro(p['fn']), num(p['f1']),
                       num(p['sensitivity']['iou_030']['f1']), num(p['sensitivity']['centro_10px']['f1'])])
    w.tabela('cj_sensibilidade', 'lrrrrrr', ['Sistema', 'TP', 'FP', 'FN', 'F1 IoU $\\geq$ 0,50', 'F1 IoU $\\geq$ 0,30',
                                             'F1 centros $\\leq$ 10 px'], linhas,
             'Contagens somadas e sensibilidades do critério de pareamento na trilha \\textit{pipeline} da comparação principal.',
             'tab:cj-sensibilidade')


def escolhas(w: Escritor, synthesis: dict):
    results = synthesis['results']
    folds = sorted({int(f) for s in results for f in results[s]['pipeline']['settings']})
    linhas = [[NOMES[s]] + [ajuste(results[s]['pipeline']['settings'].get(str(f), results[s]['pipeline']['settings'].get(f)))
                            for f in folds] for s in ordem(results)]
    w.tabela('cj_escolhas', 'l' + 'l' * len(folds), ['Sistema'] + [f'Dobra {f}' for f in folds], linhas,
             'Pós-processamento escolhido na validação interna de cada dobra (trilha \\textit{pipeline}): janela temporal $k$, '
             'fator de calibração $a$ e limiar de decisão, quando o sistema tem escore.', 'tab:cj-escolhas')


def pares(w: Escritor, synthesis: dict, track: str = 'pipeline'):
    results, boot = synthesis['results'], synthesis['bootstrap'][track]['pairs']
    sistemas = ordem(results, track)
    lider = sistemas[0]
    linhas = []
    for s in sistemas[1:]:
        key, sign = (f'{lider}|{s}', 1) if f'{lider}|{s}' in boot else (f'{s}|{lider}', -1)
        pair = boot[key]
        ci = [sign * pair['ci95'][0], sign * pair['ci95'][1]]
        wins = (pair['wins_a'], pair['wins_b']) if sign == 1 else (pair['wins_b'], pair['wins_a'])
        linhas.append([NOMES[s], num(sign * pair['difference']), intervalo(sorted(ci)), f'{wins[0]}--{wins[1]}'])
    w.tabela(f'cj_pares_{track}', 'lrrr', ['Sistema comparado', 'Diferença de F1', 'IC 95\\%', 'Vitórias por participante'],
             linhas, f'Diferença de F1 micro entre {NOMES[lider]}, de maior F1 na trilha \\textit{{{track}}}, e cada outro sistema. '
             'Vitórias: participantes em que cada um tem F1 maior.', f'tab:cj-pares-{track}',
             'Intervalo por \\textit{bootstrap} pareado por participante (2.000 réplicas, semente 42), descritivo.')


def rastreamento(w: Escritor, synthesis: dict):
    tracking = {s: v for s, v in synthesis.get('tracking', {}).items() if v}
    if not tracking:
        print('sem rastreamento: tabela cj_rastreamento pulada')
        return
    linhas = []
    for s in sorted(tracking, key=lambda s: -tracking[s]['iou']['hota']['hota']):
        h, c = tracking[s]['iou']['hota'], tracking[s]['iou']['clear']
        winners = tracking[s]['winners']
        conditions = ', '.join(winners[k] for k in sorted(winners, key=int))
        linhas.append([NOMES[s], num(h['hota']), num(h['det_a']), num(h['ass_a']), num(c['mota']), num(c['idf1']),
                       inteiro(c['id_switches']), num(tracking[s]['centro_10px']['hota']['hota']), conditions])
    try:
        from scripts.comparacao_justa import consolidar
        oracle = consolidar.tracking('oraculo')
    except FileNotFoundError:
        oracle = None
    if oracle:
        h, c = oracle['iou']['hota'], oracle['iou']['clear']
        conditions = ', '.join(oracle['winners'][k] for k in sorted(oracle['winners'], key=int))
        linhas.append(['Oráculo (caixas anotadas)', num(h['hota']), num(h['det_a']), num(h['ass_a']), num(c['mota']),
                       num(c['idf1']), inteiro(c['id_switches']), num(oracle['centro_10px']['hota']['hota']), conditions])
    w.tabela('cj_rastreamento', 'lrrrrrrrl', ['Sistema', 'HOTA', 'DetA', 'AssA', 'MOTA', 'IDF1', 'Trocas', 'HOTA centros',
                                              'Condição por dobra'], linhas,
             'Rastreamento sobre a trilha \\textit{pipeline} de cada detector nos 20 vídeos de teste, com a condição do '
             'rastreador escolhida na validação interna de cada dobra (dobras 0 a 4). Na última linha, o oráculo: as caixas '
             'anotadas como entrada do mesmo rastreador, com a mesma regra de escolha.', 'tab:cj-rastreamento')


def custo(w: Escritor):
    files = sorted((ROUND / 'custo').glob('*.json')) if (ROUND / 'custo').is_dir() else []
    if not files:
        print('sem custo: tabela cj_custo pulada')
        return
    rows = [read(f) for f in files]
    linhas = [[NOMES[r['system']], 'GPU' if r['device'] != 'cpu' else 'CPU', ajuste(r['setting']), num(r['median_ms'], 1),
               num(r['p95_ms'], 1), num(r['fps'], 1)] for r in sorted(rows, key=lambda r: (r['device'], r['median_ms']))]
    w.tabela('cj_custo', 'lllrrr', ['Sistema', 'Dispositivo', 'Pós-processamento', 'Mediana (ms)', 'p95 (ms)', 'Quadros/s'],
             linhas, 'Latência por quadro da trilha \\textit{pipeline} (modelos da dobra 1), da janela em memória à caixa '
                     'calibrada, com lote unitário, na mesma máquina.', 'tab:cj-custo')


def sementes(w: Escritor):
    base = ROUND / 'teste_sementes'
    linhas = []
    for s in REDES:
        main_test = ROUND / 'teste' / s / 'fold1' / 'resumo.json'
        main_sel = ROUND / 'treino' / s / 'fold1' / 'selecao.json'
        seeds = sorted(base.glob(f'{s}/semente*/resumo.json')) if base.is_dir() else []
        if not (main_test.is_file() and main_sel.is_file() and seeds):
            continue
        chosen = read(main_sel)['chosen']
        bruta = read(main_test)['tracks']['bruta']
        linhas.append([NOMES[s], '42', chosen['candidate'], str(chosen['epoch']), num(chosen['val_f1']), num(bruta['f1'])])
        for f in seeds:
            r = read(f)
            linhas.append([NOMES[s], str(r['seed']), '', str(r['validation_best']['epoch']), num(r['validation_best']['f1']),
                           num(r['f1'])])
    if not linhas:
        print('sem sementes: tabela cj_sementes pulada')
        return
    w.tabela('cj_sementes', 'lrlrrr', ['Rede', 'Semente', 'Candidata', 'Melhor época', 'F1 validação', 'F1 teste (bruta)'],
             linhas, 'Variação entre treinamentos da configuração escolhida na dobra 1: semente 42 (execução principal) e '
                     'sementes adicionais, com a mesma receita e regra de parada; teste da dobra 1, trilha bruta.',
             'tab:cj-sementes', 'Diagnóstico; não altera as escolhas nem a consolidação.')


def figura_participantes(synthesis: dict, destino: Path):
    results = synthesis['results']
    sistemas = ordem(results)
    participantes = sorted(results[sistemas[0]]['pipeline']['by_participant'], key=int)
    figure = Figure(figsize=(9, 3.8))
    axis = figure.add_subplot()
    matrix = [[results[s]['pipeline']['by_participant'][p]['f1'] or 0 for p in participantes] for s in sistemas]
    image = axis.imshow(matrix, aspect='auto', cmap='viridis', vmin=0, vmax=1)
    axis.set_xticks(range(len(participantes)), participantes, fontsize=7)
    axis.set_yticks(range(len(sistemas)), [NOMES[s] for s in sistemas], fontsize=7)
    axis.set_xlabel('Participante de teste')
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            axis.text(j, i, f'{value:.2f}'.replace('.', ','), ha='center', va='center', fontsize=5,
                      color='white' if value < .55 else 'black')
    figure.colorbar(image, ax=axis, label='F1 de indivíduos')
    figure.tight_layout()
    destino.mkdir(parents=True, exist_ok=True)
    figure.savefig(destino / 'cj_participantes.pdf')
    print('figura cj_participantes')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--sintese', type=Path, default=ROUND / 'sintese.json')
    parser.add_argument('--saida', type=Path, default=None, help='output directory for a provisional render')
    args = parser.parse_args()
    saida = args.saida or OUT
    figs = args.saida or FIGS
    if args.saida is None and args.sintese != ROUND / 'sintese.json':
        raise ValueError('a provisional synthesis must be rendered with --saida outside monografia/')
    if not args.sintese.is_file():
        print(f'sem sintese ({args.sintese}): tabelas de deteccao/rastreamento puladas')
        synthesis = None
    else:
        synthesis = read(args.sintese)
    fonte = args.sintese.relative_to(ROOT).as_posix() if args.sintese.is_relative_to(ROOT) else args.sintese.name
    w = Escritor(saida, fonte)
    if synthesis:
        deteccao(w, synthesis)
        escolhas(w, synthesis)
        pares(w, synthesis, 'pipeline')
        pares(w, synthesis, 'bruta')
        rastreamento(w, synthesis)
        figura_participantes(synthesis, figs)
    custo(Escritor(saida, 'resultados/comparacao_justa/round0/custo/'))
    sementes(Escritor(saida, 'resultados/comparacao_justa/round0/teste_sementes/'))


if __name__ == '__main__':
    main()
