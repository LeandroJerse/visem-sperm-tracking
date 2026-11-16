"""Build a separate seven-page analysis PDF using the existing report style."""

import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'analise/estatisticas_videos_selecao_watershed.json'
DEST = ROOT / 'analise/relatorios/watershed_videos_selecao_20261003'


def number(value, digits=6):
    return f'{float(value):.{digits}f}'.replace('.', ',')


def main():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    batch = ROOT / data['batch']
    original = batch / 'relatorios/20260922T033124797634Z/relatorio.pdf'
    assert hashlib.sha256(original.read_bytes()).hexdigest() == data['integrity']['original_report']['pdf_sha256']
    DEST.mkdir(parents=True, exist_ok=True)
    width, height = landscape(A4)
    buffer = BytesIO()
    c = Canvas(buffer, pagesize=(width, height))
    margin, usable = 32, width - 64

    def text(value, x, y, size=10, bold=False, color='#253b4b'):
        c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        c.setFillColor(HexColor(color))
        c.drawString(x, y, str(value))

    def paragraph(value, y, size=10):
        for line in simpleSplit(value, 'Helvetica', size, usable):
            text(line, margin, y, size)
            y -= size + 4
        return y - 10

    def header(title):
        c.setFillColor(HexColor('#f2f6f8'))
        c.rect(0, height - 87, width, 87, fill=1, stroke=0)
        text('WATERSHED  |  ANÁLISE DOS VÍDEOS DE SELEÇÃO', margin, height - 26, 10, True, '#167d9a')
        text(title, margin, height - 50, 20, True)
        text('Revisão em 03/10/2026 | 5 configurações congeladas | 4 vídeos | 29.250 avaliações', margin, height - 70, 8.5)
        text('Fonte: batch 20260922T025735666411Z | análise descritiva | sem ajuste de parâmetros', margin, 21, 7.5)

    def table(headers, rows, widths, y, step=25, size=10):
        c.setFillColor(HexColor('#eaf1f5'))
        c.rect(margin - 3, y - 6, usable + 6, 21, fill=1, stroke=0)
        for row_index, row in enumerate([headers, *rows]):
            x = margin
            for value, cell_width in zip(row, widths):
                assert c.stringWidth(str(value), 'Helvetica-Bold' if row_index == 0 else 'Helvetica', size) < cell_width - 5, str(value)
                text(value, x, y, size, row_index == 0)
                x += cell_width
            y -= step
        return y - 12

    header('Estabilidade do ranking e influência dos vídeos')
    y = paragraph('s063 permanece líder pelo F1 agregado de indivíduos. A diferença para s064 é 0,001812 (0,181 ponto percentual): descreve estes vídeos, sem demonstrar superioridade estatística ou generalização.', 484)
    rows = []
    for row in data['ranking']:
        ident = row['configuracao_id']
        final = float(row['f1_individuos'])
        delta = data['delta_f1_videos_minus_images'][ident]
        rows.append([ident, number(final - delta), number(final), number(delta), number(float(row['f1_aglomerados']))])
    y = table(['ID', 'F1 imagens', 'F1 vídeos', 'Variação de F1', 'F1 aglomerados'], rows, [70, 155, 155, 185, 200], y - 6)
    y = paragraph('Sensibilidade: retirar um vídeo por vez e recalcular o mesmo F1 das contagens somadas. Não há treino, novos parâmetros, validação cruzada ou mudança do ranking oficial.', y, 9)
    rows = [[r['video_retirado'], *[number(r['f1'][i]) for i in ['s063', 's064', 's061', 's062', 's098']], r['ordem'][0]] for r in data['sensitivity']]
    y = table(['Retirado', 's063', 's064', 's061', 's062', 's098', 'Líder'], rows, [83, 116, 116, 116, 116, 116, 115], y, step=24, size=9)
    paragraph('A liderança muda em duas das quatro retiradas: s061 sem o vídeo 52 e s062 sem o vídeo 54. s063 lidera sem 13 ou 29. Nenhuma configuração vence todos os vídeos; s098 lidera em 29 e 52, s061 em 13 e s063 em 54.', y, 9)
    c.showPage()

    header('Diagnóstico das perdas e dos limites de classificação')
    diag = data['leader_fn_diagnostic']
    y = paragraph('s063: 38.232 acertos, 64.529 falsas detecções e 85.027 perdas de indivíduos. O diagnóstico abaixo considera somente as caixas emitidas e preserva os pares oficiais.', 484)
    labels = {
        'caixa_individual_iou_suficiente_disputa': 'Caixa individual com IoU suficiente, disputada no pareamento',
        'caixa_aglomerado_iou_suficiente': 'Sem o caso anterior; caixa de aglomerado com IoU suficiente',
        'sobreposicao_insuficiente_caixas_emitidas': 'Sobreposição com caixa emitida, mas IoU abaixo de 0,50',
        'sem_sobreposicao_caixas_emitidas': 'Nenhuma sobreposição com caixa emitida',
    }
    rows = [[labels[k], f'{diag["fn_categories"].get(k, 0):,}'.replace(',', '.'), number(diag['fn_categories'].get(k, 0) / 85027 * 100, 2) + '%'] for k in labels]
    y = table(['Diagnóstico exclusivo, na ordem abaixo', 'Perdas', '% dos FN'], rows, [570, 100, 108], y - 5, step=28, size=9)
    y = paragraph('Entre as sobreposições insuficientes, a IoU mediana foi ' + number(diag['insufficient_iou_quantiles'][1], 4) + '; a razão mediana área da caixa emitida / área anotada foi ' + number(diag['box_area_ratio_quantiles'][1], 4) + '. Em ' + str(diag['smaller_boxes']) + ' casos a melhor caixa emitida era menor que a anotada. Área de caixa não equivale à área segmentada.', y, 9)
    y = paragraph('Os vídeos não salvaram a geometria de todas as regiões rejeitadas por área. Portanto, a ausência de caixa emitida não prova ausência de candidato e este diagnóstico não permite estimar o ganho de reduzir filtros ou aumentar caixas.', y, 9)
    y = paragraph('Pequenos: s063 localizou 133 de 5.973 ocorrências (2,23%) e classificou todas como normais. s061 localizou 818 (13,69%), mas acertou a classe de apenas uma. Todas as configurações têm área mínima 120 e classe pequeno até 120: somente área exatamente 120 pode receber essa classe.', y, 9)
    y = paragraph('Aglomerados: s098 apresenta o maior F1, 0,557139; s063 tem 0,457249. A maior acurácia condicional dos indivíduos não inclui os perdidos e é dominada pelos normais. Estes resultados não justificam substituir o critério acordado por outra métrica após observar os dados.', y, 9)
    paragraph('Conclusão diagnóstica: a limitação envolve localização, extensão das regiões e classificação por área. Nenhum ajuste foi feito nos dados de seleção ou nos vídeos finais.', y, 9)
    c.showPage()

    header('Conferência, custo computacional e continuidade')
    integrity = data['integrity']
    y = paragraph(f"Integridade: {integrity['saidas_sha256']['files']} hashes de saídas e {integrity['origens_sha256']['files']} de entradas/origens conferidos, sem divergência. PDF histórico e suas {integrity['original_report']['sources']} fontes verificados; plano e manifesto arquivados coincidem com os originais.", 484, 9)
    y = paragraph('As 29.250 avaliações foram reconciliadas com as tabelas de anotações, detecções, pares e pendentes: índices exclusivos, classes, caixas, IoU, TP/FP/FN e cobertura. A cardinalidade máxima foi conferida independentemente para ambos os grupos em todos os quadros. O desempate pela soma de IoUs não foi recalculado.', y, 9)
    y = paragraph('Os 20 MP4s foram conferidos por hash e pelos registros de decodificação completa da execução. Esta revisão não decodificou os vídeos novamente nem executou os detectores. As quatro páginas iniciais preservam o relatório original; as três últimas acrescentam esta revisão.', y, 9)
    rows = [[i, *[number(data['frame_descriptives'][i][k], 3) for k in ['tempo_ms_media', 'tempo_ms_mediana', 'tempo_ms_p95']]] for i in ['s063', 's064', 's061', 's062', 's098']]
    y = table(['ID', 'Média ms/quadro', 'Mediana ms/quadro', 'P95 ms/quadro'], rows, [90, 225, 235, 225], y, step=23, size=9)
    y = paragraph('Tempos descritivos do detector: não incluem leitura, avaliação ou exportação e não constituem benchmark controlado entre máquinas. Quadros dependentes não são réplicas independentes; são quatro vídeos, com exposição prévia na seleção em imagens.', y, 9)
    y = paragraph('Recomendação: manter s063, s064, s061, s062 e s098 e seus parâmetros congelados para a avaliação final nos vídeos 14, 24, 38 e 82. Não foi identificado impedimento nas verificações realizadas. A preparação dessa próxima etapa depende de autorização do pesquisador.', y, 9)
    paragraph('Rastreabilidade: estatisticas_videos_selecao_watershed.json e auditar_videos_selecao_watershed.py, na pasta analise/. O histórico de uso dos dados deve acompanhar a discussão metodológica do TCC.', y, 8.5)
    c.showPage(); c.save()
    writer = PdfWriter()
    writer.append(PdfReader(original))
    writer.append(PdfReader(BytesIO(buffer.getvalue())))
    for index, page in enumerate(writer.pages):
        footer = BytesIO()
        overlay = Canvas(footer, pagesize=(width, height))
        overlay.setFillColor(HexColor('#ffffff'))
        overlay.rect(width - 59, 15, 47, 18, fill=1, stroke=0)
        overlay.setFont('Helvetica', 8)
        overlay.setFillColor(HexColor('#253b4b'))
        overlay.drawString(width - 53, 21, f'{index + 1}/7')
        overlay.save()
        page.merge_page(PdfReader(BytesIO(footer.getvalue())).pages[0])
    writer.add_metadata({'/Title': 'Watershed - análise dos vídeos de seleção', '/Author': 'Pesquisa de detecção de espermatozoides'})
    result = DEST / 'analise_videos_selecao_watershed.pdf'
    with result.open('wb') as stream:
        writer.write(stream)
    assert len(PdfReader(result).pages) == 7
    record = {'pdf': result.relative_to(ROOT).as_posix(), 'pdf_sha256': hashlib.sha256(result.read_bytes()).hexdigest(),
              'source_pdf_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
              'statistics_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'pages': 7}
    (DEST / 'registro.json').write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
