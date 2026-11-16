"""Regenerable PDF and navigation for saved YOLO comparisons."""
import io
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4,landscape
from matplotlib.figure import Figure
from scripts.modernos.yolo.dataset import read,save,digest


def report(batch):
    batch=Path(batch);styles=getSampleStyleSheet();story=[];buffers=[]
    plan=read(batch/'plano.json');summary=read(batch/'resumo.json');controls=read(batch/'comparacao.json')
    def text(value,style='Normal'):story.extend([Paragraph(value,styles[style]),Spacer(1,10)])
    def chart(names,values,title):
        fig=Figure(figsize=(10,4));ax=fig.subplots();ax.bar(names,values);ax.set_title(title);ax.set_ylim(0,1);ax.tick_params(axis='x',labelrotation=20)
        fig.tight_layout();buf=io.BytesIO();fig.savefig(buf,format='png',dpi=140);buf.seek(0);buffers.append(buf);story.append(Image(buf,width=700,height=280))
    text('YOLO | indivíduos 0+2 | '+plan['phase'],'Title')
    text('Mesmos quadros e pareamento exclusivo IoU ≥ 0,50. Contagens somadas antes das métricas. Dados historicamente expostos; não é teste inédito.')
    metric=summary['aggregate']['por_grupo']['individuos']
    text('YOLO: '+', '.join(f'{k}: {v:.4f}' if isinstance(v,float) else f'{k}: {v}' for k,v in metric.items()))
    chart(['YOLO']+[c['track'].replace('_',' ') for c in controls],[metric['f1'] or 0]+[c['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0 for c in controls],'F1 de indivíduos: controles congelados e YOLO')
    story.append(PageBreak());text('Participantes e cobertura dos pequenos','Heading1')
    groups=summary['by_participant'];chart(list(groups),[v['por_grupo']['individuos']['f1'] or 0 for v in groups.values()],'F1 por participante')
    small=summary['aggregate']['cobertura_por_classe']['2'];text('Ocorrências pequenas: '+str(small))
    text('YOLO não distingue normal/pequeno: classificação de subtipo não se aplica. Classe1 não é alvo; predições sem correspondência0/2 são falsos positivos.')
    text('Mais quadros supervisionados e pré-treino externo diferenciam este sistema dos híbridos; não atribuir diferenças exclusivamente à arquitetura. Sem rastreamento.')
    SimpleDocTemplate(str(batch/'relatorio.pdf'),pagesize=landscape(A4)).build(story)
    import fitz
    pages=batch/'relatorios';pages.mkdir(exist_ok=True)
    with fitz.open(batch/'relatorio.pdf') as doc:
        for i,page in enumerate(doc):page.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(pages/f'pagina_{i+1:02}.png')
        save(batch/'verificacao_pdf.json',dict(pages=len(doc),sha256=digest(batch/'relatorio.pdf'),visual_review='pending'))
    videos=''.join(f'<h2>{Path(m["path"]).stem}</h2><video controls preload="metadata" width="960" src="{Path(m["path"]).name}"></video>' for m in read(batch/'midias.json'))
    (batch/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>YOLO — indivíduos</h1><a href="relatorio.pdf">PDF</a> | <a href="imagens/index.html">Imagens</a>'+videos,encoding='utf-8')
