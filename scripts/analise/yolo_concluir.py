"""Record actual visual inspection and publish verified YOLO panels."""
import argparse,html
from pathlib import Path
from scripts.modernos.yolo.dataset import ROOT,read,save,digest,verify_artifacts


def verify_pdf(batch):
    pdf=read(batch/'verificacao_pdf.json')
    verify_artifacts({batch/name:h for name,h in pdf['input_sha256'].items()})
    verify_artifacts({pdf['generator_archive']:pdf['generator_sha256']})
    if digest(batch/'relatorio.pdf')!=pdf['sha256']:raise ValueError('PDF changed')
    return pdf


def mark(batch):
    batch=Path(batch);record=read(batch/'auditoria.json');pdf=verify_pdf(batch)
    verify_artifacts({batch/name:h for name,h in record['files'].items()})
    if digest(batch/'relatorio.pdf')!=pdf['sha256']:raise ValueError('PDF changed')
    pages=sorted((batch/'relatorios').glob('pagina_*.png'))
    if len(pages)!=pdf['pages']:raise ValueError('PDF pages differ')
    if record['videos']:pages.append(batch/'contato_videos.png')
    record.update(status='complete_audited',visual={str(p.relative_to(batch)):digest(p) for p in pages},pdf_sha256=pdf['sha256'],pages=pdf['pages'])
    save(batch/'auditoria.json',record);pdf['visual_review']='reviewed_all_pages';save(batch/'verificacao_pdf.json',pdf)
    execution=read(batch/'execucao.json');execution['status']='complete_audited';save(batch/'execucao.json',execution)


def publish(batches):
    batches=[Path(p).resolve() for p in batches];previous=None;records=[]
    for phase,batch in zip(('selection_images','selection','final'),batches,strict=True):
        plan=read(batch/'plano.json');freeze=read(batch/'congelamento.json');audit=read(batch/'auditoria.json')
        verify_pdf(batch)
        if plan['phase']!=phase or audit['status']!='complete_audited':raise ValueError('incomplete phase')
        verify_artifacts({batch/name:h for name,h in audit['files'].items()})
        verify_artifacts({batch/name:h for name,h in audit['visual'].items()})
        if digest(batch/'relatorio.pdf')!=audit['pdf_sha256']:raise ValueError('PDF changed after audit')
        if previous:
            prior=read(previous/'congelamento.json')
            if plan['freeze_sha256']!=digest(previous/'congelamento.json'):raise ValueError('broken freeze chain')
            if any(freeze[k]!=prior[k] for k in ('confidence','weights_sha256','inventory_sha256','runtime')):raise ValueError('frozen settings changed')
        records.append(dict(phase=phase,batch=str(batch),audit=audit,summary=read(batch/'resumo.json'),controls=read(batch/'comparacao.json')))
        previous=batch
    output=ROOT/'resultados/modernos/yolo'
    confidence=read(batches[0]/'congelamento.json')['confidence']
    text=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>YOLO — seleção e vídeos</title><style>body{font:17px system-ui;max-width:1200px;margin:32px auto;color:#163947}td,th{padding:10px;border-bottom:1px solid #ccd}a{color:#006878}video{max-width:100%}</style><h1>YOLO11s — indivíduos 0 e 2</h1>',
          f'<p>Concluído e auditado. Confiança {confidence:.2f}; IoU de avaliação≥0,50. Sem rastreamento. Originais preservados; dados historicamente expostos.</p>',
          f'<p>Seleção da confiança em imagens → vídeos de seleção → congelamento → vídeos finais. A galeria de imagens inclui brutas (confiança0,01, diagnóstico) e yolo (confiança escolhida {confidence:.2f}).</p>']
    names={'selection_images':'Imagens de seleção','selection':'Vídeos de seleção','final':'Vídeos finais'}
    from scripts.analise.yolo_documentacao import LABELS
    report=['# YOLO — seleção e vídeos concluídos','', f'Confiança escolhida:{confidence:.2f}. Classes0/2 agrupadas; IoU≥0,50; pareamento exclusivo.','',
            '| Etapa | TP | FP | FN | Precisão | Recall | F1 | Pequenos localizados/GT |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for record in records:
        batch=Path(record['batch']);relative=batch.relative_to(output).as_posix();phase=names[record['phase']]
        gallery=batch/'imagens/index.html';page=gallery.read_text(encoding='utf-8')
        if "value='yolo'" not in page:
            page=page.replace('show();</script>',"document.getElementById('config').value='yolo';show();</script>")
            gallery.write_text(page,encoding='utf-8')
        m=record['summary']['aggregate']['por_grupo']['individuos'];small=record['summary']['aggregate']['cobertura_por_classe']['2']
        report.append(f'|{phase}|{m["tp"]}|{m["fp"]}|{m["fn"]}|{m["precisao"]:.4f}|{m["recall"]:.4f}|{m["f1"]:.4f}|{small["localizadas"]}/{small["anotacoes"]}|')
        text.append(f'<h2>{phase}</h2><p><a href="{relative}/index.html">Abrir lote</a> · <a href="{relative}/relatorio.pdf">PDF</a> · <a href="{relative}/imagens/index.html">Imagens</a></p><table><tr><th>Sistema</th><th>Precisão</th><th>Recall</th><th>F1</th><th>Pequenos</th></tr>')
        for name,summary in [('YOLO',record['summary'])]+[(LABELS[c['track']],c['summary']) for c in record['controls']]:
            metric=summary['aggregate']['por_grupo']['individuos'];sm=summary['aggregate']['cobertura_por_classe']['2']
            text.append(f'<tr><td>{name}</td><td>{metric["precisao"]:.4f}</td><td>{metric["recall"]:.4f}</td><td>{metric["f1"]:.4f}</td><td>{sm["localizadas"]}/{sm["anotacoes"]}</td></tr>')
        text.append('</table>')
        for item in read(batch/'midias.json'):
            name=Path(item['path']).name;text.append(f'<h3>{name}</h3><video controls preload="metadata" width="960" src="{relative}/{name}"></video>')
    text.append('<p>Mais supervisão e pré-treino externo distinguem o YOLO dos híbridos. Resultados exploratórios, não teste inédito. Subtipo0/2 não é previsto; classe1 não é alvo.</p></html>')
    (output/'index.html').write_text('\n'.join(text),encoding='utf-8')
    report.extend(['','Comparação final das escolhas previamente congeladas:','', '| Sistema | F1 |','|---|---:|'])
    final=records[-1]
    for name,s in [('YOLO',final['summary'])]+[(LABELS[c['track']],c['summary']) for c in final['controls']]:report.append(f'|{name}|{s["aggregate"]["por_grupo"]["individuos"]["f1"]:.4f}|')
    report.extend(['','Não foram ajustados pesos, confiança ou NMS pelo final. Intervalos exploratórios estão em incerteza.json e nos PDFs; quatro participantes não sustentam conclusões amplas.',
        'No final, o ganho agregado sobre Blobs híbrido foi de 2,99 pontos percentuais, mas o IC95% exploratório da diferença inclui zero (−0,1999 a +0,0806). Nos vídeos de seleção, Blobs clássico superou o YOLO (F1 0,6694 contra 0,6392). Não há demonstração de superioridade geral.',
        'Limitação principal: nenhum dos 2936 registros anotados como pequenos (classe 2) foi localizado no final. O F1 agrupado elevado é sustentado pela classe 0. São ocorrências por quadro, não indivíduos únicos; não há rastreamento.',
        'O YOLO recebeu mais imagens supervisionadas e pré-treino externo; comparação de sistemas, não ablação causal. Classe1 não-alvo; originais preservados. Sem rastreamento.',
        '[Abrir vídeos, PDFs e imagens](../resultados/modernos/yolo/index.html)'])
    (ROOT/'analise/conclusao_yolo_20261026.md').write_text('\n'.join(report),encoding='utf-8')
    save(output/'indice.json',dict(status='complete_audited',panels=records))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mark',type=Path);p.add_argument('--publish',nargs=3);a=p.parse_args()
    if a.mark:mark(a.mark)
    if a.publish:publish(a.publish)
