"""Audit saved rounds and publish the comparison; never fit or run a detector."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from unittest.mock import patch
from html import escape

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import pypdfium2 as pdfium

from scripts.hibridos.ciclo_blobs_escalas import ROOT, INDEX, read, audit, scores
from scripts.analise.relatorio_blobs_escalas import report

OLD_BATCHES = [
    '20261005T192905562703Z', '20261005T215956555596Z',
    '20261005T225243897307Z', '20261005T225341845689Z',
    '20261005T225353210733Z', '20261005T225409762273Z',
]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def revised_report(directory):
    """Keep frozen report code and first PDF; suppress only dense bar labels."""
    target = directory / 'relatorio_revisado.pdf'
    if target.exists():
        return target
    stage = ROOT / 'tmp/pdfs/escalas_round1_revisao'
    stage.mkdir(parents=True, exist_ok=True)
    for name in ['resumo.json', 'plano.json']:
        shutil.copy2(directory / name, stage / name)
    for path in directory.glob('exemplo_*.jpg'):
        shutil.copy2(path, stage / path.name)
    original = Axes.bar_label

    def readable_labels(self, container, *args, **kwargs):
        return [] if len(container) > 12 else original(self, container, *args, **kwargs)

    with patch.object(Axes, 'bar_label', readable_labels):
        pdf = report(stage)
    shutil.copy2(pdf, target)
    save(directory / 'revisao_layout.json', {
        'reason': 'Suprimir rótulos sobrepostos das 27 barras; valores preservados na tabela.',
        'original_pdf_sha256': digest(directory / 'relatorio.pdf'),
        'revised_pdf_sha256': digest(target),
        'builder': str(Path(__file__).relative_to(ROOT)),
        'builder_sha256': digest(__file__),
        'frozen_report_builder_unchanged': True,
        'metrics_changed': False,
    })
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--renderizar', action='store_true')
    args = parser.parse_args()
    index = read(INDEX)
    assert set(index['completed']) == set(map(str, range(6)))
    base = INDEX.parent
    for name, expected in index['sources'].items():
        assert digest(name) == expected, name
    for name, expected in index['code'].items():
        assert digest(ROOT / name) == expected, name
    results = []
    evaluations = 0
    for number in range(6):
        directory = ROOT / index['completed'][str(number)]
        data = read(directory / 'resumo.json')
        assert read(directory / 'execucao.json')['status'] == 'completed'
        for trial in data['candidates']:
            rows = read(directory / f"predicoes_oof_{trial['id']}.json")
            assert len(rows) == 133 and audit(rows) == trial['oof']
            assert len(trial['folds']) == 9
            for fold in trial['folds']:
                assert not set(fold['train']) & set(fold['validation'])
            evaluations += len(rows)
        rows = read(directory / 'predicoes_SVM.json')
        assert len(rows) == 45 and audit(rows) == data['external']
        evaluations += len(rows)
        old_directory = base / f'round{number}' / ('batch__' + OLD_BATCHES[number])
        old = read(old_directory / 'resumo.json')
        if number == 0:
            old = {'external': next(r for r in old['results'] if r['id'] == 'SVM')}
        pdf = revised_report(directory) if number == 1 else directory / 'relatorio.pdf'
        if args.renderizar:
            output = ROOT / 'tmp/pdfs' / f'escalas_final_round{number}'
            output.mkdir(parents=True, exist_ok=True)
            document = pdfium.PdfDocument(str(pdf))
            for page in range(len(document)):
                document[page].render(scale=1.35).to_pil().save(output / f'page{page + 1}.png')
            document.close()
        results.append({'round': number, 'new': data, 'old': old,
                        'pdf': pdf.relative_to(base).as_posix(),
                        'old_pdf': (old_directory / 'relatorio.pdf').relative_to(base).as_posix()})
    fourth, fifth = [ROOT / index['completed'][str(n)] for n in (4, 5)]
    assert read(fourth / 'predicoes_SVM.json') == read(fifth / 'predicoes_SVM.json')
    assert read(fourth / 'predicoes_oof_r4c05.json') == read(fifth / 'predicoes_oof_r5c01.json')
    save(ROOT / 'analise/verificacao_blobs_escalas_fechamento.json', {
        'completed_rounds': list(range(6)), 'conditions_including_controls': 48,
        'reevaluated_frames': evaluations, 'unchanged_originals': len(index['sources']),
        'unchanged_frozen_sources': len(index['code']), 'disjoint_logo_folds': True,
        'round5_exact_reproduction': True, 'detectors_or_training_executed': False,
        'pdfs': [r['pdf'] for r in results],
        'visual_review': 'See revisao_relatorio.json in each batch.',
    })
    fig = Figure(figsize=(10, 4)); FigureCanvasAgg(fig); ax = fig.subplots()
    for key, label, color in [('old', 'Ciclo anterior', '#8b5b34'), ('new', 'Novo ciclo', '#147d92')]:
        ax.plot(range(6), [scores(r[key]['external'])['f1'] for r in results], 'o-', label=label, color=color)
    ax.axhline(.6793893129770993, linestyle='--', color='#555', label='Clássico s082: 0,6794')
    ax.set(xlabel='Round', ylabel='F1 de indivíduos', ylim=(0, 1), xticks=range(6), title='Mesmo painel externo: 45 imagens, 3 participantes')
    ax.legend(); fig.tight_layout(); fig.savefig(base / 'comparacao_escalas_logo.png', dpi=160)
    rows = ''
    for r in results:
        n, o = scores(r['new']['external']), scores(r['old']['external'])
        rows += f"<tr><td>round{r['round']}</td><td>{o['f1']:.4f}</td><td>{n['f1']:.4f}</td><td>{n['recall']:.4f}</td><td>{n['tp']} / {n['fp']} / {n['fn']}</td><td>{r['new']['external']['aggregate']['cobertura_por_classe']['2']['localizadas']}/41</td><td><a href='{r['old_pdf']}'>Anterior</a> · <a href='{r['pdf']}'>Novo</a></td></tr>"
    by_group = ''
    for video, value in results[-1]['new']['external']['by_video'].items():
        new = value['por_grupo']['individuos']
        old = results[-1]['old']['external']['by_video'][video]['por_grupo']['individuos']
        by_group += f"<tr><td>{escape(video)}</td><td>{old['f1']:.4f}</td><td>{new['f1']:.4f}</td><td>{new['tp']} / {new['fp']} / {new['fn']}</td></tr>"
    html = f"""<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>Blobs — comparação dos rounds</title>
    <style>body{{font:17px/1.6 system-ui;color:#183444;background:#f2f5f7;max-width:1100px;margin:35px auto;padding:0 24px}}section{{background:white;border-radius:10px;padding:24px;margin:20px 0}}h1,h2{{line-height:1.2}}table{{border-collapse:collapse;width:100%}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}a{{color:#08687e}}img{{width:100%}}strong{{color:#143c4a}}</style>
    <h1>Blobs: comparação dos rounds 0–5</h1><p>Novo ciclo escalas/LOGO concluído. Ciclo anterior preservado. Apenas imagens; não há vídeos novos deste ciclo.</p>
    <section><h2>Melhora parcial, substituição ainda não demonstrada</h2><p>Round5 novo: F1 <strong>0,6774</strong>, anterior: <strong>0,6682</strong>. Novo encontra 462/633 indivíduos (antes 432), mas gera 269 falsos positivos (antes 228). Melhor clássico s082: F1 <strong>0,6794</strong>, 445 TP e 232 FP. Pequenos: <strong>0/41</strong> nos três. O critério de superar os controles não foi cumprido; nenhum dado antigo foi apagado.</p></section>
    <section><h2>Mesmos rounds, mesmas imagens externas</h2><img src='comparacao_escalas_logo.png' alt='F1 antigo e novo por round'><table><tr><th>Round</th><th>F1 anterior</th><th>F1 novo</th><th>Recall novo</th><th>TP / FP / FN</th><th>Pequenos</th><th>PDFs</th></tr>{rows}</table><p>F1 calculado depois de somar TP/FP/FN. Classes 0 e 2 juntas; IoU ≥ 0,50, pareamento exclusivo. O round5 é reprodução, não uma nova busca. O PDF revisado do round1 corrige apenas rótulos sobrepostos no gráfico; o original foi preservado.</p></section>
    <section><h2>Variação por participante — round5</h2><table><tr><th>Participante</th><th>F1 anterior</th><th>F1 novo</th><th>TP / FP / FN novo</th></tr>{by_group}</table></section>
    <section><h2>Treinamento e limites</h2><p>133 quadros de nove participantes; validação cruzada deixando um participante fora por fold. Normalização e SVM ajustados só nos participantes de treino de cada fold. A busca adaptativa reutiliza os folds: não é validação cruzada aninhada. O antigo s004 foi retreinado nos mesmos nove folds como controle; seu F1 OOF é 0,4838 contra 0,6015 do novo. Não comparar diretamente esses valores com o OOF histórico de dois folds.</p><p>Os 45 quadros externos pertencem a outros três participantes, mas já foram observados historicamente. Este painel é descritivo, não um teste inédito. Resultados agregados não demonstram significância estatística nem superioridade em vídeos.</p><p>Escolha: SimpleBlob claro, margem 6 px, repetibilidade 3, HOG, SVM linear C=1 e corte 1,5. Foram avaliadas 48 condições contando controles e reprodução. O novo gerador oferece caixas adequadas para apenas 7/93 pequenos no treino; todas as sete propostas positivas de pequeno vêm do participante 35. O SVM não recupera indivíduos sem propostas adequadas. O round2 escuro cobriu 76/93 pequenos, porém com F1 total 0,0742; é uma hipótese futura, não uma configuração aprovada.</p></section>
    <section><h2>Arquivos e rastreabilidade</h2><p><a href='ciclo_escalas_logo.json'>Índice exato dos batches</a> · <a href='../../../analise/conclusao_blobs_escalas_logo.md'>Conclusão e metodologia</a> · <a href='../../../algoritmos/hibridos/blobs_escalas.py'>Código candidato</a></p><p>Modelos em algoritmos/hibridos/modelos/blobs/roundN/&lt;batch&gt;. O campo inference_module de model.json identifica o carregador correto. Antigo blobs.py permanece intacto; o candidato ainda não foi promovido.</p></section></html>"""
    (base / 'comparacao_escalas_logo.html').write_text(html, encoding='utf-8')
    print(json.dumps({'evaluations': evaluations, 'rounds': 6, 'index': str(base / 'comparacao_escalas_logo.html')}))


if __name__ == '__main__':
    main()
