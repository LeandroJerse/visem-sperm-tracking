"""Reconcile persisted cases and metrics; render contact sheets for human QA."""
from pathlib import Path
from PIL import Image,ImageDraw
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.ciclo import INDEX
from scripts.temporais.frames import file_digest
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.relatorio_temporal import generate_report
from scripts.temporais.executar import annotations
import numpy as np


def audit_batch(batch,refresh_report=True):
    batch=Path(batch);plan=read(batch/'plano.json');summary=read(batch/'resumo.json')
    expected={r['id'] for r in plan['samples']};counts=[]
    source_truth={s['id']:annotations(s) for s in plan['samples'] if 'annotation_path' in s}
    if 'videos' in plan:
        from scripts.temporais.frames import probe_video
        for video in plan['videos']:
            metadata=probe_video(video['video_path'])
            for item in video['annotations']:
                if file_digest(item['path'])!=item['sha256']:raise ValueError('video annotation source changed')
                source_truth[f'{video["participant"]}:{item["frame_index"]}']=annotations(dict(metadata,annotation_path=item['path']))
    for trial in summary['trials']:
        rows=read(batch/f'predicoes_{trial["id"]}.json')
        if len(rows)!=len(expected) or {r['id'] for r in rows}!=expected:raise ValueError('incomplete or duplicated predictions')
        for row in rows:
            if row['id'] in source_truth and not np.array_equal(np.asarray(row['annotations']).reshape(-1,5),np.asarray(source_truth[row['id']]).reshape(-1,5)):raise ValueError('saved annotation differs from source')
        fresh=evaluate_predictions(rows,{r['id']:r['annotations'] for r in rows})
        for group in ('individuos','aglomerados'):
            if fresh['aggregate']['por_grupo'][group]!=trial['summary']['aggregate']['por_grupo'][group]:raise ValueError('stored metrics differ from recomputation')
        trial['summary']=fresh;counts.append(dict(id=trial['id'],frames=len(rows),predictions=sum(len(r['boxes']) for r in rows)))
    save(batch/'resumo.json',summary)
    if refresh_report:generate_report(batch)
    verification=read(batch/'verificacao_pdf.json');pages=[batch/'relatorios'/f'pagina_{i+1:02d}.png' for i in range(verification['pages'])]
    contacts=[]
    for start in range(0,len(pages),6):
        selected=pages[start:start+6];canvas=Image.new('RGB',(1263,ceil_rows(len(selected))*472),'#d9dfe3');draw=ImageDraw.Draw(canvas)
        for i,path in enumerate(selected):
            image=Image.open(path).convert('RGB');image.thumbnail((621,438))
            x=(i%2)*631;y=(i//2)*472;draw.text((x+8,y+3),path.name,fill='black');canvas.paste(image,(x+5,y+25))
        target=batch/'relatorios'/f'contato_{start//6+1:02d}.png';canvas.save(target);contacts.append(str(target))
    result=dict(status='counts_and_metrics_checked_visual_pending',conditions=counts,pdf_sha256=file_digest(batch/'relatorio.pdf'),contacts=contacts)
    save(batch/'auditoria.json',result);return result


def ceil_rows(count):return (count+1)//2


if __name__=='__main__':
    index=read(INDEX);results={}
    for key,batch in {**index['rounds'],**index.get('panels',{})}.items():
        results[key]=audit_batch(batch);print('AUDIT',key,results[key]['contacts'],flush=True)
    save(ROOT/'analise/auditoria_ciclo_temporal.json',results)
