"""Compose the final descriptive analysis from audited frozen results."""

import csv
import hashlib
import json
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'analise/estatisticas_videos_final_watershed.json'
DEST = ROOT / 'analise/relatorios/watershed_videos_final_20261003'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value, digits=6):
    return f'{float(value):.{digits}f}'.replace('.', ',')


def main():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    batch = ROOT / data['batch']
    original = batch / 'relatorios/20261003T180942197862Z/relatorio.pdf'
    assert digest(original) == data['integrity']['original_report']['pdf_sha256']
    assert digest(batch / 'execucao.json') == data['manifest_sha256']
    with (batch / 'origens/resumo_configuracoes_videos_selecao.csv').open(encoding='utf-8-sig', newline='') as stream:
        selection = {r['configuracao_id']: r for r in csv.DictReader(stream)}
    ranking = data['ranking']
    ids = [r['configuracao_id'] for r in ranking]
    leader = ids[0]
    assert leader == data['diagnostic_config_id']
    assert sum(r['frames'] for r in data['reconciliation'].values()) == 29550
    delta = float(ranking[0]['f1_individuos']) - float(ranking[1]['f1_individuos'])
    changed = sum(r['ordem'][0] != leader for r in data['sensitivity'])
    pages = []

    def section(title, items):
        pages.append((title, items))

    def para(text):
        return ('paragraph', text)

    def table(headers, rows, widths):
        return ('table', headers, rows, widths)

    section('Ranking final e influência dos vídeos', [
        para(f'{leader} tem o maior F1 agregado de indivíduos: {number(ranking[0]["f1_individuos"])}. A diferença para {ids[1]} é {number(delta)} ({number(delta * 100, 3)} ponto percentual). É um resultado descritivo, sem demonstração de superioridade estatística.'),
        table(['ID', 'F1 seleção vídeos', 'F1 final', 'Precisão final', 'Recall final'],
              [[r['configuracao_id'], number(selection[r['configuracao_id']]['f1_individuos']), *[number(r[k]) for k in ['f1_individuos', 'precisao_individuos', 'recall_individuos']]] for r in ranking], [60, 190, 170, 170, 180]),
        para('A mudança entre partições não é ganho de treinamento: os parâmetros são os mesmos e os vídeos diferem. s098 passou do quinto para o primeiro posto; s063 apresentou o maior recall final de indivíduos.'),
        para('Sensibilidade descritiva: retirar um vídeo por vez e recalcular F1 das contagens restantes. Não é validação cruzada, novo critério de seleção ou ajuste de parâmetros.'),
        table(['Retirado', *ids, 'Líder'], [[r['video_retirado'], *[number(r['f1'][i]) for i in ids], r['ordem'][0]] for r in data['sensitivity']], [80, 116, 116, 116, 116, 116, 110]),
        para(f'A liderança muda em {changed} das quatro retiradas. s098 lidera nos vídeos 14, 38 e 82; s063 lidera em 24. Nenhuma configuração vence todos os vídeos. As cinco permanecem registradas; o teste final não escolhe automaticamente uma configuração para uso.'),
    ])
    diagnostic = data['leader_fn_diagnostic']
    labels = {
        'caixa_individual_iou_suficiente_disputa': 'Caixa individual suficiente, disputada no pareamento',
        'caixa_aglomerado_iou_suficiente': 'Sem caso anterior; caixa de aglomerado suficiente',
        'sobreposicao_insuficiente_caixas_emitidas': 'Sobreposição com caixa emitida; IoU menor que 0,50',
        'sem_sobreposicao_caixas_emitidas': 'Nenhuma sobreposição com caixa emitida',
    }
    total_fn = int(ranking[0]['fn_individuos'])
    assert sum(diagnostic['fn_categories'].values()) == total_fn
    section('Cobertura, classificação e diagnóstico das perdas', [
        para('Referência: 156.516 normais, 2.936 pequenos e 6.601 aglomerados. São ocorrências por quadro. Todos os pequenos anotados estão no vídeo 82; aglomerados estão somente em 14 e 24. Essas classes têm suporte em menos vídeos que o agregado.'),
        table(['ID', 'Pequenos localizados', 'Classe 2 correta', 'F1 aglomerados'],
              [[r['configuracao_id'], f"{r['localizadas_classe_2']}/2936 ({number(float(r['recall_classe_2']) * 100, 2)}%)", r['matriz_2_2'], number(r['f1_aglomerados'])] for r in ranking], [60, 280, 200, 230]),
        para('A acurácia condicional exclui os indivíduos perdidos e é dominada pelos normais. O mínimo de área 120 e a classe pequeno até 120 restringem essa previsão a regiões de exatamente 120 pixels. Aglomerados têm baixo F1 em todas as configurações finais.'),
        para(f'Diagnóstico exclusivo dos {total_fn:,} FN de {leader}, na ordem abaixo, usando todas as caixas emitidas no mesmo quadro:'.replace(',', '.')),
        table(['Diagnóstico', 'FN', '% dos FN'], [[labels[k], str(diagnostic['fn_categories'].get(k, 0)), number(diagnostic['fn_categories'].get(k, 0) / total_fn * 100, 2)] for k in labels], [570, 90, 120]),
        para(f'Nas sobreposições insuficientes: IoU mediana {number(diagnostic["insufficient_iou_quantiles"][1], 4)}; razão mediana área da caixa emitida/anotada {number(diagnostic["box_area_ratio_quantiles"][1], 4)}; {diagnostic["smaller_boxes"]} caixas menores. Área de caixa difere de área segmentada.'),
        para('Regiões rejeitadas não têm geometria completa salva nos vídeos. Ausência de sobreposição emitida não prova ausência de candidato, nem permite estimar o ganho de alterar filtros ou caixas. Nenhuma alteração foi realizada.'),
    ])
    integrity = data['integrity']
    section('Integridade, tempos e conclusão do Watershed', [
        para(f'Conferidos {integrity["saidas_sha256"]["files"]} hashes de saídas e {integrity["origens_sha256"]["files"]} de entradas/origens, sem divergência. Código arquivado: {integrity["archived_code_files"]} arquivos. PDF original: quatro páginas e {integrity["original_report"]["sources"]} fontes verificadas.'),
        para('Reconciliadas as 29.550 avaliações: caixas, índices, exclusividade, IoU, classes, pares, pendentes, TP/FP/FN, cobertura e matriz 0/2. Cardinalidade máxima conferida independentemente nos dois grupos, quadro a quadro. O desempate pela soma de IoUs não foi recalculado.'),
        para('Os vinte MP4s foram conferidos por hash e registros de decodificação integral do executor. Esta análise não reexecutou detecção, não decodificou novamente os MP4s e não inspecionou visualmente todos os seus quadros. A conferência não valida biologicamente as anotações.'),
        table(['ID', 'Média ms/quadro', 'Mediana ms/quadro', 'P95 ms/quadro'], [[i, *[number(data['frame_descriptives'][i][k], 3) for k in ['tempo_ms_media', 'tempo_ms_mediana', 'tempo_ms_p95']]] for i in ids], [70, 230, 240, 230]),
        para('Tempos descritivos do detector; excluem decodificação, avaliação, desenho e gravação. Ambiente e ordem da execução limitam diferenças finas. Não representam velocidade integral nem benchmark controlado.'),
        para('O ciclo de desenvolvimento, seleção e avaliação final do Watershed está documentado. s098 apresenta o maior F1 final; s063 oferece maior recall. A variação entre vídeos e a baixa cobertura/classificação de pequenos e aglomerados limitam o método.'),
        para('Quatro vídeos e dependência temporal não sustentam tratar 29.550 avaliações como réplicas independentes. Não foram introduzidos testes de significância, intervalos de confiança ou nova busca. A partição final não implica dados historicamente inéditos.'),
        para('Próxima etapa proposta: consolidar a comparação com limiarização e blobs, mediante autorização e preservando os critérios. Nenhum novo algoritmo ou experimento foi iniciado.'),
    ])
    DEST.mkdir(parents=True, exist_ok=True)
    width, height = landscape(A4)
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(width, height))
    markdown = ['# Watershed: análise da avaliação final em vídeos', '', 'Revisão: 03/10/2026. Batch: `' + batch.name + '`.', '', 'Protocolo: indivíduos 0 e 2 juntos, pareamento exclusivo com IoU mínimo 0,50; F1 das contagens somadas. Aglomerados separados. As quatro páginas originais do PDF foram preservadas, com paginação atualizada, seguidas desta análise.', '']

    def text(value, x, y, size=9, bold=False):
        canvas.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        canvas.setFillColor(HexColor('#253b4b'))
        canvas.drawString(x, y, str(value))

    for title, items in pages:
        canvas.setFillColor(HexColor('#f2f6f8'))
        canvas.rect(0, height - 87, width, 87, fill=1, stroke=0)
        text('WATERSHED | ANÁLISE DOS VÍDEOS FINAIS', 32, height - 26, 10, True)
        text(title, 32, height - 50, 18, True)
        text('03/10/2026 | 5 configurações congeladas | vídeos 14, 24, 38 e 82 | 29.550 avaliações', 32, height - 70, 8.5)
        text('Fonte: batch 20261003T173630992371Z | análise descritiva | parâmetros preservados', 32, 21, 7.5)
        y = 484
        markdown.extend(['## ' + title, ''])
        for item in items:
            if item[0] == 'paragraph':
                for line in simpleSplit(item[1], 'Helvetica', 9, width - 64):
                    text(line, 32, y)
                    y -= 12
                y -= 9
                markdown.extend([item[1], ''])
            else:
                _, headers, rows, widths = item
                canvas.setFillColor(HexColor('#eaf1f5'))
                canvas.rect(29, y - 5, width - 58, 18, fill=1, stroke=0)
                for index, row in enumerate([headers, *rows]):
                    x = 32
                    for value, cell_width in zip(row, widths):
                        assert canvas.stringWidth(str(value), 'Helvetica-Bold' if index == 0 else 'Helvetica', 9) < cell_width - 4, value
                        text(value, x, y, 9, index == 0)
                        x += cell_width
                    y -= 21
                y -= 8
                markdown.append('| ' + ' | '.join(headers) + ' |')
                markdown.append('| ' + ' | '.join(['---'] * len(headers)) + ' |')
                markdown.extend('| ' + ' | '.join(map(str, r)) + ' |' for r in rows)
                markdown.append('')
            assert y >= 42, (title, y)
        canvas.showPage()
    canvas.save()
    writer = PdfWriter()
    writer.append(PdfReader(original))
    writer.append(PdfReader(BytesIO(buffer.getvalue())))
    for index, page in enumerate(writer.pages):
        footer = BytesIO()
        overlay = Canvas(footer, pagesize=(width, height))
        overlay.setFillColor(HexColor('#ffffff'))
        overlay.rect(width - 59, 15, 47, 18, fill=1, stroke=0)
        overlay.setFillColor(HexColor('#253b4b'))
        overlay.setFont('Helvetica', 8)
        overlay.drawString(width - 53, 21, f'{index + 1}/7')
        overlay.save()
        page.merge_page(PdfReader(BytesIO(footer.getvalue())).pages[0])
    writer.add_metadata({'/Title': 'Watershed - análise da avaliação final', '/Author': 'Pesquisa de detecção de espermatozoides'})
    result = DEST / 'analise_videos_final_watershed.pdf'
    with result.open('wb') as stream:
        writer.write(stream)
    assert len(PdfReader(result).pages) == 7
    markdown.extend(['## Arquivos e reprodução', '', '- [PDF de sete páginas](relatorios/watershed_videos_final_20261003/analise_videos_final_watershed.pdf).', '- [Estatísticas e auditoria](estatisticas_videos_final_watershed.json): resultados por vídeo, sensibilidade, tempos, falhas sem TP e diagnóstico.', '- `auditar_videos_final_watershed.py`: auditoria sobre os arquivos salvos, sem detector.', '- `gerar_analise_videos_final_watershed.py`: composição deste documento e do PDF.', '', '```powershell', '.venv/Scripts/python.exe -B -X utf8 scripts/analise/auditar_videos_final_watershed.py', '.venv/Scripts/python.exe -B -X utf8 scripts/analise/gerar_analise_videos_final_watershed.py', '```', '', 'Os resultados experimentais e os dados originais foram preservados. As saídas desta análise ficam fora do batch.', ''])
    document = ROOT / 'analise/analise_videos_final_watershed.md'
    document.write_text('\n'.join(markdown), encoding='utf-8')
    record = {'pdf': result.relative_to(ROOT).as_posix(), 'pdf_sha256': digest(result), 'source_pdf_sha256': digest(original), 'statistics_sha256': digest(SOURCE), 'builder_sha256': digest(Path(__file__)), 'document_sha256': digest(document), 'pages': 7}
    (DEST / 'registro.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
