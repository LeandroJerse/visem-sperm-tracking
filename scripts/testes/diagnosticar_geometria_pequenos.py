"""Post-hoc, non-exclusive geometry diagnostics from saved round-one proposals."""
from pathlib import Path
import numpy as np
from scripts.temporais.planos import ROOT,read,save
from algoritmos.hibridos.proposals import overlap


def main():
    index=read(ROOT/'resultados/ciclo_pequenos_20261019.json');tracks={}
    for key,path in index['rounds'].items():
        if not key.endswith('/round1'):continue
        batch=Path(path);group={}
        for trial in read(batch/'resumo.json')['trials']:
            values={0:[],2:[]}
            for row in read(batch/('predicoes_'+trial['id']+'.json')):
                truth=np.asarray(row['annotations'],float).reshape(-1,5)
                boxes=np.asarray(row['stages']['proposals'],float).reshape(-1,4)
                for cls in (0,2):
                    selected=truth[truth[:,0]==cls,1:];matrix=overlap(selected,boxes)
                    for i,box in enumerate(selected):
                        if len(boxes):
                            j=int(np.argmax(matrix[i]));candidate=boxes[j]
                            iou=float(matrix[i,j]);ratio=candidate[2]*candidate[3]/(box[2]*box[3])
                        else:iou=0.;ratio=0.
                        values[cls].append([box[2],box[3],iou,ratio])
            group[trial['id']]={}
            for cls,rows in values.items():
                a=np.asarray(rows)
                group[trial['id']][str(cls)]=dict(count=len(a),median_gt_wh=np.median(a[:,:2],axis=0).tolist(),
                    best_iou_quantiles=np.quantile(a[:,2],[.1,.5,.9]).tolist(),covered_at_05=int(np.sum(a[:,2]>=.5)),
                    median_best_proposal_area_ratio=float(np.median(a[:,3])))
        tracks[key]=group
    save(ROOT/'analise/diagnostico_geometria_pequenos_round1_20261019.json',dict(
        note='Post-hoc diagnostic only. Non-exclusive best IoU, not detection F1. No annotation or metric changes. Area ratios include arbitrary first-box ties at zero IoU.',
        tracks=tracks))


if __name__=='__main__':main()
