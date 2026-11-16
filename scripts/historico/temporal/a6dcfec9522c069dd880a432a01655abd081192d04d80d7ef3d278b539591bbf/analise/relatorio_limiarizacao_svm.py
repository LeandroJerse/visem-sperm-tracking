"""PDF reports from saved hybrid results only; never runs experiments."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.utils import ImageReader


def generate_report(directory):
    directory = Path(directory).resolve()
    target = directory/'relatorio.pdf'
    if target.exists():
        raise FileExistsError(f'Report already exists: {target}')
    sources = {}
    def read(path):
        path = directory/path
        content = path.read_bytes()
        sources[path.relative_to(directory).as_posix()] = hashlib.sha256(content).hexdigest()
        return json.loads(content.decode('utf-8-sig'))
    styles = getSampleStyleSheet()
    styles['BodyText'].fontSize = 9
    styles['BodyText'].leading = 13
    story = []
    def text(value, style='BodyText'):
        story.append(Paragraph(escape(str(value)), styles[style]))
        story.append(Spacer(1, 8))
    def table(rows, widths=None):
        cells = [[Paragraph(escape(str(v)), styles['BodyText']) for v in row] for row in rows]
        obj = Table(cells, colWidths=widths, repeatRows=1, hAlign='LEFT')
        obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dbe7f2')),
                                ('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#bcc9d5')),
                                ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
                                ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        story.append(obj);story.append(Spacer(1,12))
    def number(v):
        return '-' if v is None else f'{v:.4f}'
    text(f'{directory.name} | Limiarização híbrida e SVM','Title')
    text('Relatório gerado a partir dos resultados salvos. Nenhuma detecção ou treinamento é executado pelo gerador.')
    text('Protocolo: 133 quadros de treino e 45 de validação, separados por participante. Dados de desenvolvimento já expostos; não são um teste inédito. IoU 0,50; indivíduos = classes 0/2, aglomerados = classe 1. Casos indefinidos são exibidos como “-”.')
    entries = []
    if directory.name == 'round0':
        coverage = read(Path('coverage_audit.json'))
        entries.append(('h01', None, None, 'Treino inviável: pequenos pareados em apenas um participante.'))
        entries.append(('h02',read(Path('train_h02/report.json')),read(Path('validation_h02/report.json')),None))
        text('Inspeção: seis quadros, 36 avaliações. h00/h01 equivalentes. h03/h04 foram sondagens sem treinamento. A SVM nos quadros de treino é somente diagnóstico.')
    else:
        plan = read(Path('plan.json'))
        for name in plan['configurations']:
            status = read(Path(name)/'training/execution.json')
            if status['status'] == 'completed':
                entries.append((name,read(Path(name)/'training/report.json'),read(Path(name)/'validation/report.json'),None))
            else:
                entries.append((name,None,None,status.get('error','Treino não concluído')))
    rows = [['Configuração','Estado','F1 indivíduos','F1 aglomerados']]
    for name,training,validation,error in entries:
        metrics = validation['branches']['enhanced_svm']['groups']['por_grupo'] if validation else None
        rows.append([name,'Bloqueado' if error else 'Treinado e avaliado',number(metrics['individuos']['f1']) if metrics else '-',number(metrics['aglomerados']['f1']) if metrics else '-'])
    table(rows,[240,200,150,150])
    text('Leitura: macro-F1 interno mede classificação apenas dos candidatos pareados. F1 de detecção inclui perdas e falsas detecções. A SVM não tem classe de rejeição de fundo. Um bloqueio de folds não demonstra desempenho inferior da configuração.')
    for name,training,validation,error in entries:
        story.append(PageBreak());text(name,'Heading1')
        if error:
            text(error)
            if directory.name != 'round0':
                cache = read(Path(name)/'extraction/cache.json')
                table([['Participante','Normais','Aglomerados','Pequenos']]+[[g,c['0'],c['1'],c['2']] for g,c in cache['matched_by_group_class'].items()],[240,165,165,170])
            continue
        config = training['configuration'];base=config['base']
        text(f"Segmentação: {config['method']}; polaridade {base['polaridade']}; janela {config['window_size']}; offset {config['offset']}; gaussiana {config['gaussian_size']}; fundo {config['background_size']}; área mínima {base['area_minima']}; máxima {base['area_maxima']}. Fechamento: {base['fechamento']}. Abertura: {base['abertura']}.")
        text(f"SVM: {training['best_parameters']}; seed {training['seed']}; pares {training['counts']}; macro-F1 interno {number(training['best_cv_macro_f1'])}.")
        if training.get('fold_protocol'):
            text(f"Protocolo interno: {training['fold_protocol']}. Participantes fixos em todas as configurações; a seed registrada não sorteia esses folds.")
        table([['Fold','Participantes do treino','Participantes da validação interna']]+[[i+1,', '.join(f['train_groups']),', '.join(f['validation_groups'])] for i,f in enumerate(training['folds'])],[60,340,340])
        rows=[['Caminho / grupo','TP','FP','FN','Precisão','Recall','F1']]
        for branch,values in validation['branches'].items():
            for group,m in values['groups']['por_grupo'].items():
                rows.append([f'{branch} / {group}',m['tp'],m['fp'],m['fn'],number(m['precisao']),number(m['recall']),number(m['f1'])])
        table(rows,[270,60,75,60,90,90,95])
        story.append(PageBreak());text(f'{name} | classes e participantes','Heading1')
        values=validation['branches']['enhanced_svm']
        table([['Classe','TP','FP','FN','Precisão','Recall','F1']]+[[c,m['tp'],m['fp'],m['fn'],number(m['precisao']),number(m['recall']),number(m['f1'])] for c,m in values['per_class'].items()],[100,90,90,90,120,100,150])
        table([['Vídeo','F1 indivíduos','F1 aglomerados']]+[[v,number(s['groups']['por_grupo']['individuos']['f1']),number(s['groups']['por_grupo']['aglomerados']['f1'])] for v,s in values['by_video'].items()],[240,250,250])
    pictures = sorted(directory.glob('train_*.png'))
    if directory.name == 'round0':
        pictures += sorted((directory/'inspecao').glob('*/*/comparison.png'))
    if not pictures:
        text('Esta rodada não possui painéis PNG salvos. As máscaras e tabelas por quadro permanecem nas pastas de resultados; não foram reprocessadas para este relatório.')
    for index,path in enumerate(pictures):
        if index % 2 == 0:story.append(PageBreak())
        text(path.relative_to(directory).as_posix(),'Heading3')
        w,h=ImageReader(str(path)).getSize()
        width=min(740,195*w/h)
        story.append(Image(str(path),width=width,height=width*h/w));story.append(Spacer(1,12))
        sources[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    story.append(PageBreak());text('Procedência e limites','Heading1')
    text('Os relatórios de treino e validação de cada configuração são as fontes primárias. A geração não altera os registros históricos, não escolhe vencedores e não transforma desempenho de desenvolvimento em resultado final.')
    text('Os hashes completos das fontes e do PDF estão no arquivo relatorio_pdf.json, ao lado deste documento. Originais da base não foram modificados.')
    for path in sources:text(path)
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#536577'))
        canvas.drawString(40,22,f'{directory.name} | Desenvolvimento - limiarização + SVM')
        canvas.drawRightString(800,22,f'Página {doc.page}')
    temporary=directory/'relatorio.tmp.pdf'
    SimpleDocTemplate(str(temporary),pagesize=landscape(A4),rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=40,title=f'{directory.name} - Limiarização híbrida').build(story,onFirstPage=footer,onLaterPages=footer)
    temporary.rename(target)
    metadata={'status':'completed','pdf':target.name,'pdf_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'sources_sha256':sources,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (directory/'relatorio_pdf.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    return target


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--round-directory',type=Path,required=True)
    print(generate_report(parser.parse_args().round_directory))
