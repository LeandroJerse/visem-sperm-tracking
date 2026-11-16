"""Generate the thesis tables and figures from saved result files; no experiment is run.

Every number in monografia/tabelas comes from the JSON files named in FONTES;
a missing source skips its tables and is reported, never filled in.
"""
import json
from pathlib import Path

from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'monografia/tabelas'
FIGS = ROOT / 'monografia/figs'
FONTES = dict(
    evidencias=ROOT / 'analise/sintese_global_20261028/evidencias.json',
    geometria=ROOT / 'resultados/geometria_20261116.json',
    rastreamento=ROOT / 'resultados/rastreamento_20261116.json',
    round1=ROOT / 'resultados/modernos/yolo_round1/indice.json',
    cruzada=ROOT / 'resultados/modernos/yolo_cv/indice.json',
)
SISTEMAS = {'limiarizacao_classico': 'Limiarização clássica', 'limiarizacao_hibrido': 'Limiarização híbrida',
            'blobs_classico': 'Blobs clássico', 'blobs_hibrido': 'Blobs híbrido',
            'watershed_classico': 'Watershed clássico', 'watershed_hibrido': 'Watershed híbrido',
            'YOLO': 'YOLO11s', 'yolo': 'YOLO11s'}
ORDEM = ['limiarizacao_classico', 'limiarizacao_hibrido', 'blobs_classico', 'blobs_hibrido',
         'watershed_classico', 'watershed_hibrido', 'YOLO']
ALFAS = {'a100': '1,0', 'a050': '0,5', 'a000': '0,0'}
DETECTORES = {'yolo': 'YOLO11s', 'blobs_hibrido': 'Blobs híbrido', 'oraculo': 'Oráculo'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def num(value, digits=3):
    return '--' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def inteiro(value):
    return f'{int(value):,}'.replace(',', '.')


def tabela(nome: str, colunas: str, cabecalho: list, linhas: list, legenda: str, rotulo: str, fonte: str):
    corpo = '\n'.join('    ' + ' & '.join(str(c) for c in linha) + r' \\' for linha in linhas)
    texto = (f'% Gerado por scripts/monografia/gerar_tabelas.py a partir de {fonte}. Nao editar a mao.\n'
             '\\begin{table}[H]\n  \\centering\n  \\caption{' + legenda + '}\n  \\label{' + rotulo + '}\n'
             '  \\small\n  \\begin{tabular}{' + colunas + '}\n    \\toprule\n    '
             + ' & '.join(cabecalho) + ' \\\\\n    \\midrule\n' + corpo + '\n    \\bottomrule\n  \\end{tabular}\n'
             '  \\fonte{Elaborada pelo autor.}\n\\end{table}\n')
    (OUT / f'{nome}.tex').write_text(texto, encoding='utf-8')


def paineis(evidencias: dict):
    nomes = {'selection_images': ('imagens de seleção', 'tab:painel-imagens'),
             'selection': ('vídeos de seleção', 'tab:painel-selecao'), 'final': ('vídeos finais', 'tab:painel-final')}
    for fase, (titulo, rotulo) in nomes.items():
        linhas = []
        for chave in ORDEM:
            r = next(x for x in evidencias['rows'] if x['phase'] == fase and x['key'] == chave)
            m, c2 = r['metric'], r['coverage']['2']
            linhas.append([SISTEMAS[chave], inteiro(m['tp']), inteiro(m['fp']), inteiro(m['fn']), num(m['precisao']), num(m['recall']),
                           num(m['f1']), num(r['macro_f1']), f"{inteiro(c2['localizadas'])}/{inteiro(c2['anotacoes'])}"])
        tabela(f'painel_{fase}', 'lrrrrrrrr',
               ['Sistema', 'TP', 'FP', 'FN', 'Precisão', 'Revocação', 'F1', 'F1 macro', 'Classe 2'], linhas,
               f'Escolhas congeladas dos sete sistemas nos {titulo}: indivíduos (classes 0 e 2), IoU $\\geq$ 0,50. '
               'F1 macro é a média dos F1 por participante; a última coluna traz as ocorrências de classe 2 localizadas.',
               rotulo, 'analise/sintese_global_20261028/evidencias.json')
    fig = Figure(figsize=(7.2, 3.2))
    ax = fig.subplots()
    largura = 0.38
    for i, (fase, cor, rot) in enumerate((('selection', '#4d5d6c', 'Vídeos de seleção'), ('final', '#2a8c82', 'Vídeos finais'))):
        valores = [next(x for x in evidencias['rows'] if x['phase'] == fase and x['key'] == k)['metric']['f1'] for k in ORDEM]
        ax.bar([j + i * largura for j in range(len(ORDEM))], valores, largura, color=cor, label=rot)
    ax.set_xticks([j + largura / 2 for j in range(len(ORDEM))], [SISTEMAS[k].replace(' ', '\n') for k in ORDEM], fontsize=7)
    ax.set_ylim(0, 1)
    ax.set_ylabel('F1 de indivíduos (IoU ≥ 0,50)')
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGS / 'f1_sistemas.pdf')


def temporal(evidencias: dict):
    linhas = []
    for t in evidencias['temporal']:
        linhas.append([t['label'], num(t['control']['f1']), t['temporal']['id'].replace('_', r'\_'), num(t['temporal']['f1']),
                       t['frozen'].replace('_', r'\_'), num(t['selected']['f1'])])
    tabela('temporal', 'lrlrlr', ['Trilha', 'F1 $k=1$', 'Agregação testada', 'F1 agregado', 'Escolha congelada', 'F1 da escolha'],
           linhas, 'Ciclo temporal nos vídeos finais: controle de um quadro, melhor agregação de $k$ quadros levada ao painel '
           'e escolha congelada na seleção.', 'tab:temporal', 'analise/sintese_global_20261028/evidencias.json')


def geometria(indice: dict):
    congelado = indice['freezes']['systems']
    linhas, sens = [], []
    resumo = {fase: read(Path(indice['panels'][fase]) / 'resumo.json') for fase in ('selection', 'final')}
    for sistema in ('yolo', 'limiarizacao_hibrido', 'blobs_hibrido', 'watershed_hibrido'):
        linha = [SISTEMAS[sistema]]
        for fase in ('selection', 'final'):
            for alfa in ALFAS:
                valor = resumo[fase]['systems'][sistema]['conditions'][alfa]['summary']['aggregate']['por_grupo']['individuos']['f1']
                celula = num(valor)
                linha.append(f'\\textbf{{{celula}}}' if congelado[sistema]['winner'] == alfa else celula)
        linhas.append(linha)
        for fase, nome in (('selection', 'Seleção'), ('final', 'Final')):
            c = resumo[fase]['systems'][sistema]['conditions'][congelado[sistema]['winner']]
            sens.append([SISTEMAS[sistema], nome, ALFAS[congelado[sistema]['winner']],
                         num(c['summary']['aggregate']['por_grupo']['individuos']['f1']),
                         num(c['sensitivity']['iou_030']['aggregate']['f1']), num(c['sensitivity']['centro_10px']['aggregate']['f1'])])
    tabela('geometria', 'lrrrrrr', ['Sistema'] + [f'$a={v}$' for v in ALFAS.values()] * 2, linhas,
           'Calibração do tamanho das caixas: F1 de indivíduos (IoU $\\geq$ 0,50) nos vídeos de seleção (três primeiras '
           'colunas) e nos vídeos finais (três últimas). Em negrito, a condição congelada na seleção.',
           'tab:geometria', 'resultados/geometria_20261116.json')
    tabela('sensibilidade', 'llrrrr', ['Sistema', 'Painel', '$a$', 'F1 IoU $\\geq$ 0,50', 'F1 IoU $\\geq$ 0,30', 'F1 centro $\\leq$ 10 px'],
           sens, 'Sensibilidade ao critério de pareamento para as condições congeladas da calibração de geometria.',
           'tab:sensibilidade', 'resultados/geometria_20261116.json')


def rastreamento(indice: dict):
    congelado = indice['freezes']['detectors']
    for fase, titulo in (('selection', 'vídeos de seleção'), ('final', 'vídeos finais')):
        resumo = read(Path(indice['panels'][fase]) / 'resumo.json')
        linhas = []
        for detector, dados in resumo['detectors'].items():
            for nome, m in dados['combined'].items():
                h, c, hc = m['iou']['hota'], m['iou']['clear'], m['centro_10px']['hota']
                marca = '$^{*}$' if congelado[detector]['winner'] == nome else ''
                linhas.append([DETECTORES[detector], nome + marca, num(h['hota']), num(h['det_a']), num(h['ass_a']), num(h['loc_a']),
                               num(c['mota']), num(c['idf1']), inteiro(c['id_switches']), num(hc['hota'])])
        tabela(f'rastreamento_{fase}', 'llrrrrrrrr',
               ['Detector', 'Cond.', 'HOTA', 'DetA', 'AssA', 'LocA', 'MOTA', 'IDF1', 'Trocas', 'HOTA centros'], linhas,
               f'Rastreamento nos {titulo}. HOTA com similaridade IoU; MOTA, IDF1 e trocas de identidade em IoU $\\geq$ 0,50; '
               'última coluna com similaridade por centros ($\\leq$ 10 px). $^{*}$ condição congelada na seleção.',
               f'tab:rastreamento-{fase}', 'resultados/rastreamento_20261116.json')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    etapas = {'evidencias': [paineis, temporal], 'geometria': [geometria], 'rastreamento': [rastreamento]}
    for fonte, funcoes in etapas.items():
        if not FONTES[fonte].exists():
            print('AUSENTE', fonte, FONTES[fonte])
            continue
        dados = read(FONTES[fonte])
        for funcao in funcoes:
            funcao(dados)
        print('OK', fonte)
    print(sorted(p.name for p in OUT.glob('*.tex')))


if __name__ == '__main__':
    main()
