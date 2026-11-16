"""Read-only geometry diagnosis of saved k=1 development proposals."""
import joblib,numpy as np
from algoritmos.hibridos.proposals import overlap
from scripts.temporais.planos import ROOT,read,save


def run():
    coverage={};geometry={}
    for entry in read(ROOT/'analise/preparacao_controles_treino_temporal.json'):
        family=entry['family'];path=ROOT/f'algoritmos/hibridos/modelos/{family}/temporal/cycle_20261018/features'/f"{entry['fingerprint']}.joblib"
        rows=joblib.load(path);summary=dict(frames=len(rows),proposals=sum(r['proposal_audit']['proposals'] for r in rows))
        for label in ('0','1','2'):
            count=sum(r['proposal_audit']['annotated_objects'][label] for r in rows)
            covered=sum(r['proposal_audit']['covered_objects'][label] for r in rows)
            summary[label]=dict(annotations=count,covered_nonexclusive=covered,coverage=covered/count if count else None)
        coverage[family]=summary;classes={}
        for label in (0,2):
            objects=[]
            for row in rows:
                boxes=row['boxes'];centers=boxes[:,:2]+boxes[:,2:]/2
                for gt in row['annotations'][row['annotations'][:,0]==label,1:]:
                    hits=(centers[:,0]>=gt[0])&(centers[:,0]<=gt[0]+gt[2])&(centers[:,1]>=gt[1])&(centers[:,1]<=gt[1]+gt[3])
                    iou=overlap(gt.reshape(1,4),boxes)[0] if len(boxes) else np.array([])
                    best=float(iou.max()) if len(iou) else 0.;ratio=None
                    if hits.any():
                        candidate=boxes[np.flatnonzero(hits)[np.argmax(iou[hits])]];ratio=float(np.prod(candidate[2:])/np.prod(gt[2:]))
                    objects.append(dict(sample=row['id'],best_iou=best,center_inside=bool(hits.any()),area_ratio=ratio))
            bad=[r for r in objects if r['best_iou']<.5 and r['center_inside']]
            classes[str(label)]=dict(annotations=len(objects),covered=sum(r['best_iou']>=.5 for r in objects),
                                    center_inside_but_iou_below_05=len(bad),no_center_inside=sum(not r['center_inside'] for r in objects),
                                    median_area_ratio_failed_center=float(np.median([r['area_ratio'] for r in bad])) if bad else None,objects=objects)
        geometry[family]=classes
    save(ROOT/'analise/cobertura_propostas_controles_temporais.json',coverage)
    save(ROOT/'analise/geometria_propostas_controles_temporais.json',geometry)
    return coverage,geometry

if __name__=='__main__':
    coverage,_=run();print(coverage)
