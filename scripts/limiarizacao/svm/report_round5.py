"""Verify completed round5 outputs and render an auditable comparison."""

import hashlib

import html

import json

from pathlib import Path

def main():

    directory = Path(__file__).resolve().parent

    root = directory.parents[2]

    output = root/'resultados/frame-to-frame/limiarizacao_svm/round5'

    data = json.loads((output/'report.json').read_text(encoding='utf-8'))

    completion = json.loads((output/'completion.json').read_text(encoding='utf-8'))

    assert completion['status'] == 'completed'

    for path, digest in completion['output_sha256'].items():

        assert hashlib.sha256((output/path).read_bytes()).hexdigest() == digest, path

    provenance = json.loads((directory/'provenance.json').read_text(encoding='utf-8'))

    for source in provenance['inputs']:

        for key, digest in [('imagem','sha256_imagem'), ('anotacao','sha256_anotacao')]:

            assert hashlib.sha256((root/source[key]).read_bytes()).hexdigest() == source[digest]

    old = root/'resultados/frame-to-frame/limiarizacao_svm/round0'

    old_report = json.loads((old/'validation_h02/report.json').read_text(encoding='utf-8'))

    rows = []

    for name, item in data.items():

        if 'training_blocked' in item:

            rows.append({'configuration': name, 'blocked': item['training_blocked']})

            continue

        # Read authoritative UTF-8 reports; the original consolidated snapshot

        # used the Windows default encoding for its explanatory text.

        training = json.loads((output/name/'training/report.json').read_text(encoding='utf-8'))

        validation = json.loads((output/name/'validation/report.json').read_text(encoding='utf-8'))

        assert len(training['sources']) == 133 and len(validation['sources']) == 45

        assert not ({s['group_id'] for s in training['sources']} & {s['group_id'] for s in validation['sources']})

        assert validation['branches']['baseline']['groups'] == old_report['branches']['baseline']['groups']

        for fold in training['folds']:

            assert not (set(fold['train_groups']) & set(fold['validation_groups']))

        metrics = validation['branches']['enhanced_svm']['groups']['por_grupo']

        rows.append({'configuration': name, 'training_counts': training['counts'],

                     'unmatched': item['assignments'].get('unmatched', 0),

                     'ambiguous': item['assignments'].get('ambiguous', 0),

                     'cv_macro_f1': training['best_cv_macro_f1'], 'validation': metrics})

    audit = {'original_hashes_verified': 356, 'results': rows,

             'scope': 'Development validation previously exposed; no final-test access or automatic selection.'}

    with (output/'audit.json').open('x',encoding='utf-8') as handle:

        json.dump(audit,handle,ensure_ascii=False,indent=2)

    parts = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Round5 — limiarização SVM</title>',

             '<style>body{font:17px system-ui;max-width:1150px;margin:40px auto;padding:20px;color:#192c3c;background:#f8fafc}td,th{padding:12px;border:1px solid #ddd}table{border-collapse:collapse}a{color:#1463aa}</style>',

             '<h1>Round5 — comparação com folds fixos</h1><p>133 quadros de treino e 45 de validação, participantes separados. Quatro configurações já extraídas, incluindo o controle elipse 5×5. Mesmos folds explícitos por participante em todas: 11/23/36 e 15/19/21/22/35/60. C=1, gamma=0,1. Nenhuma busca por seed.</p>',

             '<p>Dados de desenvolvimento já expostos. Os resultados não estimam desempenho em um teste inédito. Não houve acesso ao conjunto final.</p>',

             '<table><tr><th>Configuração</th><th>Pares 0/1/2</th><th>Sem par (treino)</th><th>F1 indivíduos</th><th>F1 aglomerados</th></tr>']

    previous = old_report['branches']['enhanced_svm']['groups']['por_grupo']

    parts.append(f'<tr><td>Round0 h02</td><td>759 / 66 / 17</td><td>476646</td><td>{previous["individuos"]["f1"]:.6f}</td><td>{previous["aglomerados"]["f1"]:.6f}</td></tr>')

    for round_name, config_name in [('round2', 'g3_a24_c5'), ('round3', 'g3_a24_c5_f5')]:
        reference = json.loads((output.parent/round_name/'report.json').read_text(encoding='utf-8'))[config_name]
        counts = reference['training']['counts']
        metrics = reference['validation']['branches']['enhanced_svm']['groups']['por_grupo']
        parts.append(f'<tr><td>{round_name} {config_name}</td><td>{counts["0"]} / {counts["1"]} / {counts["2"]}</td><td>{reference["assignments"]["unmatched"]}</td><td>{metrics["individuos"]["f1"]:.6f}</td><td>{metrics["aglomerados"]["f1"]:.6f}</td></tr>')

    for row in rows:

        if 'blocked' in row:

            parts.append(f'<tr><td>{row["configuration"]}</td><td colspan="4">{html.escape(row["blocked"])}</td></tr>')

            continue

        metrics = row['validation']; counts = row['training_counts']

        parts.append(f'<tr><td>{row["configuration"]}</td><td>{counts["0"]} / {counts["1"]} / {counts["2"]}</td><td>{row["unmatched"]}</td><td>{metrics["individuos"]["f1"]:.6f}</td><td>{metrics["aglomerados"]["f1"]:.6f}</td></tr>')

    parts.append('</table><p>Pares são associações conservadoras de treino, não métricas completas de detecção. Candidatos sem par não são automaticamente fundo. A SVM não possui classe de rejeição.</p><h2>Arquivos</h2>')

    for name in data:

        for filename in ['extraction/cache.json','training/report.json','validation/report.json']:

            if (output/name/filename).exists():

                parts.append(f'<p><a href="{name}/{filename}">{name} — {filename}</a></p>')

    parts.append('<p>Conferidos os hashes das saídas e 356 hashes de entradas originais; baseline idêntico ao round0; partições separadas. Código do algoritmo e avaliadores preservado. Sem escolha automática de vencedor.</p></html>')

    (output/'index.html').write_text(''.join(parts),encoding='utf-8')

    print(json.dumps(audit,ensure_ascii=False,indent=2))

if __name__ == '__main__':

    main()

