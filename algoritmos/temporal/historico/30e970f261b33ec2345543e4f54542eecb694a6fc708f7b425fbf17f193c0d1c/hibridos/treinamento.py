"""Training-only grouped selection for each independent hybrid."""
import numpy as np
from .features import describe, assign
from .proposals import gray
from .learning import group_folds, predict_record
from scripts.analise.avaliacao_deteccao import Objeto
from scripts.analise.avaliacao_individuos import avaliar, agregar


def training_record(image, boxes, annotations, sample):
    features=describe(image,boxes)
    labels=assign(boxes,annotations)
    labels[(labels==3)&((features[:,5]>.015)|(features[:,14]>.012))]=-1
    source=gray(image)
    grid=np.array([[x,y,20,20] for y in range(0,source.shape[0]-20,24)
                   for x in range(0,source.shape[1]-20,24)],float).reshape(-1,4)
    accepted=[]
    for x,y,w,h in grid[assign(grid,annotations)==3]:
        patch=source[int(y):int(y+h),int(x):int(x+w)].astype(float)/255
        if patch.std()<=.015 and np.hypot(*np.gradient(patch)).mean()<=.012:
            accepted.append((x,y,w,h))
    if len(accepted)>40:
        accepted=np.array(accepted)[np.random.default_rng(42).choice(len(accepted),40,replace=False)]
    return {'group':sample['group_id'],'video_id':sample['video_id'],'frame':sample['frame'],
        'split':sample['split'],'boxes':boxes,'features':features,'labels':labels,
        'annotations':annotations,'extra_negatives':describe(image,np.array(accepted).reshape(-1,4))}


def objects(annotations):
    return [Objeto(i,int(a[0]),*map(float,a[1:])) for i,a in enumerate(annotations)]


def evaluated_row(record,boxes,labels):
    detections=[Objeto(i,int(label),*map(float,box)) for i,(box,label) in enumerate(zip(boxes,labels))]
    return {'video_id':record['video_id'],'frame':record['frame'],
        'annotations':record['annotations'].tolist(),'boxes':np.asarray(boxes).tolist(),
        'labels':np.asarray(labels).tolist(),'evaluation':avaliar(objects(record['annotations']),detections)}


def summarize(rows):
    return {'aggregate':agregar([r['evaluation'] for r in rows]),
        'by_video':{v:agregar([r['evaluation'] for r in rows if r['video_id']==v])
                    for v in sorted({r['video_id'] for r in rows})}}


def select_model(records,module,config,options,thresholds):
    if any(r['split']!='train' for r in records):
        raise ValueError('selection accepts training records only')
    trials=[];best=None;best_rows=None
    for option in options:
        folds=[];collected={t:[] for t in thresholds}
        for train_groups,valid_groups in group_folds(records):
            train=[r for r in records if r['group'] in train_groups]
            valid=[r for r in records if r['group'] in valid_groups]
            model=module.train(train,option,config,0.)
            folds.append({'train':train_groups,'validation':valid_groups,'counts':model['counts']})
            for threshold in thresholds:
                for r in valid:
                    boxes,labels,_=predict_record(r,model,threshold)
                    collected[threshold].append(evaluated_row(r,boxes,labels))
        for threshold,rows in collected.items():
            trial={'options':option,'threshold':threshold,'folds':folds,**summarize(rows)}
            trials.append(trial)
            if best is None or trial['aggregate']['por_grupo']['individuos']['f1']>best['aggregate']['por_grupo']['individuos']['f1']:
                best,best_rows=trial,rows
    model=module.train(records,best['options'],config,best['threshold'])
    return model,best,trials,best_rows
