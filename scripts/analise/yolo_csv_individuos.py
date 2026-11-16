"""Re-evaluate saved YOLO boxes against original labels and export auditable CSVs."""
import csv
import json
from pathlib import Path
from scripts.modernos.yolo.dataset import ROOT, INVENTORY, read, save, digest, verify_artifacts
from scripts.temporais.inventario import read_annotations
from scripts.analise.avaliacao_temporal import objects
from scripts.analise.avaliacao_individuos import avaliar, agregar

def write_csv(path, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),delimiter=';')
        writer.writeheader();writer.writerows(rows)

def main():
    inventory=read(INVENTORY); videos={str(v['participant']):v for v in inventory['videos']}
    for panel in read(ROOT/'resultados/modernos/yolo/indice.json')['panels']:
        batch=Path(panel['batch']);rows=read(batch/'predicoes_yolo.json')
        audit=read(batch/'auditoria.json');verify_artifacts({batch/name:h for name,h in audit['files'].items()})
        target=batch/'csv_individuos';target.mkdir(exist_ok=True)
        evaluations=[];frame_rows=[];matches=[];errors=[];detections=[]
        for row in rows:
            participant=str(row['participant']);video=videos[participant];frame=row['frame_index']
            annotation=video['annotations'][frame]
            verify_artifacts({annotation['path']:annotation['sha256']})
            truth=[[c,(x-w/2)*video['width'],(y-h/2)*video['height'],w*video['width'],h*video['height']]
                   for c,x,y,w,h in read_annotations(Path(annotation['path']))]
            assert truth==row['annotations'],row['id']
            predicted=objects([[label,*box] for label,box in zip(row['labels'],row['boxes'])])
            result=avaliar(objects(truth),predicted);evaluations.append((participant,result))
            metric=result['por_grupo']['individuos'];small=result['cobertura_por_classe']['2']
            frame_rows.append(dict(video=participant,quadro=frame,**metric,pequenos_gt=small['anotacoes'],pequenos_tp=small['localizadas']))
            pairs=[p for p in result['pares'] if p['grupo']=='individuos']
            matched_truth={p['indice_anotacao'] for p in pairs};matched_pred={p['indice_deteccao'] for p in pairs}
            for p in pairs:matches.append(dict(video=participant,quadro=frame,anotacao=p['indice_anotacao'],deteccao=p['indice_deteccao'],classe_original=p['classe_anotacao'],iou=p['iou']))
            for i,(box,score) in enumerate(zip(row['boxes'],row['scores'])):
                detections.append(dict(video=participant,quadro=frame,deteccao=i,x=box[0],y=box[1],largura=box[2],altura=box[3],confianca=score,resultado='TP' if i in matched_pred else 'FP'))
                if i not in matched_pred:errors.append(dict(video=participant,quadro=frame,tipo='FP',indice=i,classe_original=''))
            for i,item in enumerate(truth):
                if item[0] in (0,2) and i not in matched_truth:errors.append(dict(video=participant,quadro=frame,tipo='FN',indice=i,classe_original=item[0]))
        aggregate=agregar([e for _,e in evaluations]);expected=read(batch/'resumo.json')['aggregate']
        assert aggregate['por_grupo']['individuos']==expected['por_grupo']['individuos']
        summary=[]
        for group in ['TOTAL']+sorted({p for p,_ in evaluations}):
            a=aggregate if group=='TOTAL' else agregar([e for p,e in evaluations if p==group])
            summary.append(dict(video=group,quadros=a['quantidade_quadros'],**a['por_grupo']['individuos']))
        for name,table in [('resumo',summary),('por_quadro',frame_rows),('pares_tp',matches),('erros_fp_fn',errors),('deteccoes',detections)]:write_csv(target/f'{name}.csv',table)
        save(target/'verificacao.json',dict(status='verified',phase=panel['phase'],frames=len(rows),metric=aggregate['por_grupo']['individuos'],original_annotations_checked=True,predictions_sha256=digest(batch/'predicoes_yolo.json'),csv_sha256={p.name:digest(p) for p in target.glob('*.csv')}))
        print(panel['phase'],aggregate['por_grupo']['individuos'],flush=True)

if __name__=='__main__':main()
