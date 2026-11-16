"""Non-exclusive proposal coverage, separate from matched detection metrics."""
import numpy as np
from scripts.analise.avaliacao_temporal import objects
from scripts.analise.avaliacao_individuos import avaliar


def case_audit(truth, stages, boxes, labels, label_semantics='native_classes'):
    coverage={}
    for name,rows in stages.items():
        coverage[name]=[i for i,gt in enumerate(truth) if int(gt[0]) in (0,2)
                        and stage_coverage([gt],{name:rows})[name][str(int(gt[0]))]['covered']]
    matching=avaliar(objects(truth),objects([[label,*box] for label,box in zip(labels,boxes)]))
    if label_semantics=='individual_only':
        matching['classificacao_individuos']=None
        for pair in matching['pares']:pair['classe_correta']=None
        matching['classification_applicable']=False
    return dict(covered_annotation_indices=coverage,matching=matching,
                note='Coverage is non-exclusive; stage differences are not additive causes.')


def stage_coverage(truth, stages):
    result={}
    for name,rows in stages.items():
        boxes=np.asarray(rows,float).reshape(-1,4)
        counts={str(c):dict(annotations=0,covered=0) for c in (0,2)}
        for c,x,y,w,h in truth:
            if int(c) not in (0,2):continue
            group=counts[str(int(c))];group['annotations']+=1
            if len(boxes):
                overlap=np.maximum(0,np.minimum(boxes[:,0]+boxes[:,2],x+w)-np.maximum(boxes[:,0],x))*np.maximum(0,np.minimum(boxes[:,1]+boxes[:,3],y+h)-np.maximum(boxes[:,1],y))
                union=w*h+boxes[:,2]*boxes[:,3]-overlap
                group['covered']+=int(np.any(np.divide(overlap,union,out=np.zeros_like(overlap),where=union>0)>=.5))
        result[name]=counts
    return result
