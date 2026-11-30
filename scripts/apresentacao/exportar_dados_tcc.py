"""Exports the numbers shown in the defence presentation from saved results (no experiment is run).

Sources: resultados/comparacao_justa/round0/sintese.json, custo/*.json, teste_sementes/*,
teste/<net>/fold1/resumo.json and the development-cycle syntheses used by the thesis tables.
Output: apresentacao/data/dados.js (window.TCC = {...}).

  .venv/Scripts/python.exe -m scripts.apresentacao.exportar_dados_tcc
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUND = ROOT / 'resultados/comparacao_justa/round0'
OUT = ROOT / 'apresentacao/data/dados.js'
NOMES = {'limiar_classico': 'Limiarização', 'blobs_classico': 'Blobs', 'watershed_classico': 'Watershed',
         'limiar_hibrido': 'Limiarização + SVM', 'blobs_hibrido': 'Blobs + SVM', 'watershed_hibrido': 'Watershed + SVM',
         'yolo11s': 'YOLO11s', 'faster_rcnn': 'Faster R-CNN', 'ssdlite_mobilenet': 'SSDLite'}
FAMILIA = {'limiar_classico': 'classico', 'blobs_classico': 'classico', 'watershed_classico': 'classico',
           'limiar_hibrido': 'hibrido', 'blobs_hibrido': 'hibrido', 'watershed_hibrido': 'hibrido',
           'yolo11s': 'profundo', 'faster_rcnn': 'profundo', 'ssdlite_mobilenet': 'profundo'}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def r(x, d=4):
    return None if x is None else round(float(x), d)


def main():
    s = read(ROUND / 'sintese.json')
    sistemas = {}
    for k, v in s['results'].items():
        entry = dict(nome=NOMES[k], familia=FAMILIA[k])
        for t in ('bruta', 'pipeline'):
            p = v[t]
            entry[t] = dict(f1=r(p['f1']), macro=r(p['macro_f1']), precisao=r(p['precision']), revocacao=r(p['recall']),
                            tp=p['tp'], fp=p['fp'], fn=p['fn'],
                            ic=[r(x) for x in s['bootstrap'][t]['f1_ci95'][k]],
                            iou30=r(p['sensitivity']['iou_030']['f1']), centro=r(p['sensitivity']['centro_10px']['f1']),
                            pequenos=p['coverage']['2']['localizadas'], pequenos_total=p['coverage']['2']['anotacoes'],
                            participantes={pp: r(x['f1']) for pp, x in p['by_participant'].items()},
                            escolhas=p.get('settings'))
        tr = s['tracking'].get(k)
        if tr:
            h, c = tr['iou']['hota'], tr['iou']['clear']
            entry['rastreamento'] = dict(hota=r(h['hota']), deta=r(h['det_a']), assa=r(h['ass_a']), loca=r(h['loc_a']),
                                         mota=r(c['mota']), idf1=r(c['idf1']), trocas=c['id_switches'],
                                         ids_previstas=c.get('predicted_identities'), ids_reais=c.get('truth_identities'),
                                         hota_centros=r(tr['centro_10px']['hota']['hota']), condicoes=tr['winners'])
        sistemas[k] = entry
    pares = {}
    for t in ('bruta', 'pipeline'):
        pares[t] = {key: dict(dif=r(v['difference']), ic=[r(x) for x in v['ci95']], vitorias=[v['wins_a'], v['wins_b']])
                    for key, v in s['bootstrap'][t]['pairs'].items()}
    custo = []
    for f in sorted((ROUND / 'custo').glob('*.json')):
        c = read(f)
        custo.append(dict(sistema=c['system'], dispositivo=c['device'], k=c['setting'].get('k'), a=c['setting'].get('alpha'),
                          mediana=r(c['median_ms'], 1), p95=r(c['p95_ms'], 1)))
    sementes = {}
    for net in ('yolo11s', 'faster_rcnn', 'ssdlite_mobilenet'):
        main_run = read(ROUND / 'teste' / net / 'fold1' / 'resumo.json')['tracks']['bruta']
        values = [dict(semente=42, f1=r(2 * main_run['tp'] / (2 * main_run['tp'] + main_run['fp'] + main_run['fn'])))]
        for f in sorted((ROUND / 'teste_sementes' / net).glob('semente*/resumo.json')):
            d = read(f)
            values.append(dict(semente=d['seed'], f1=r(d['f1'])))
        sementes[net] = values
    from scripts.comparacao_justa import consolidar
    oracle = consolidar.tracking('oraculo')
    oraculo_cj = dict(hota=r(oracle['iou']['hota']['hota']), assa=r(oracle['iou']['hota']['ass_a']),
                      trocas=oracle['iou']['clear']['id_switches'])
    dados = dict(gerado_em=datetime.now(timezone.utc).isoformat(), fonte='resultados/comparacao_justa/round0',
                 sistemas=sistemas, oraculo=oraculo_cj, pares=pares, custo=custo, sementes=sementes,
                 ciclos=dict(selecao={'faster_rcnn': 0.591, 'yolo11s': 0.639, 'blobs_classico': 0.669, 'blobs_hibrido': 0.539},
                             final={'faster_rcnn': 0.850, 'yolo11s': 0.812, 'blobs_hibrido': 0.782, 'blobs_classico': 0.497},
                             yolo_calibrado=[0.812, 0.866], oraculo_hota=0.992, yolo_hota=0.577))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text('window.TCC = ' + json.dumps(dados, ensure_ascii=False, indent=1) + ';\n', encoding='utf-8')
    print(OUT.relative_to(ROOT), round(OUT.stat().st_size / 1024, 1), 'KB')


if __name__ == '__main__':
    main()
