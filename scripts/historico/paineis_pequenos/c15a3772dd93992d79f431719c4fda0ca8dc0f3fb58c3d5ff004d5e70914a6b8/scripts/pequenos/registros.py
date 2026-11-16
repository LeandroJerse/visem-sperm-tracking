"""Verified round-zero pixels and frozen proposals reused for spatial contrasts."""
import hashlib,json,sys
from importlib.metadata import version
from pathlib import Path
import cv2,joblib,numpy as np
from algoritmos.classicos.pequenos import generate_proposals,recover_boxes,merge_proposals
from algoritmos.hibridos.features import describe,assign
from algoritmos.hibridos.proposals import overlap
from algoritmos.hibridos.comum import classic_result
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest


def identity(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def source_hashes():
    return {p.relative_to(ROOT).as_posix():file_digest(p) for folder in ('algoritmos/classicos','algoritmos/hibridos','algoritmos/temporal','scripts/pequenos','scripts/temporais','scripts/analise') for p in (ROOT/folder).glob('*.py')}


def environment():
    return dict(python=sys.version,packages={p:version(p) for p in ('numpy','scipy','scikit-learn','opencv-python','scikit-image','joblib')})


def verify_inputs(request):
    items=read(request)['images']
    for item in items:
        if file_digest(item['path'])!=item['sha256']:raise ValueError('frozen input changed')
    return {r['id']:r for r in items}


def classic_labels(areas,reference):
    params=reference['config']['classic']['parametros']
    limits=params['watershed']['segmentacao']['classificacao'] if reference['family']=='watershed' else params['classificacao']
    return np.where(areas<=limits['area_maxima_pequeno'],2,np.where(areas>=limits['area_minima_aglomerado'],1,0))


def classic_output(boxes,labels,legacy_count):
    keep=list(range(legacy_count))
    order=sorted(range(legacy_count,len(boxes)),key=lambda i:tuple(boxes[i]))
    for i in order:
        same=[j for j in keep if (labels[j]==1)==(labels[i]==1)]
        if not same or not np.any(overlap(boxes[i:i+1],boxes[same])>.5):keep.append(i)
    return boxes[keep],labels[keep]


def build_records(plan0,round0,condition):
    batch=Path(round0);cid=condition['input_id']
    pred=batch/f'predicoes_{cid}.json';request=batch/f'pedido_{cid}.json'
    payload=dict(condition={k:v for k,v in condition.items() if k not in ('id','small_weight')},
                 predictions_sha256=file_digest(pred),inputs_sha256=file_digest(request),code=source_hashes(),environment=environment())
    inputs=verify_inputs(request)
    key=identity(payload);directory=ROOT/'resultados/cache/pequenos_20261019';directory.mkdir(parents=True,exist_ok=True)
    path=directory/(key+'.joblib')
    if path.exists():
        if file_digest(path)!=read(path.with_suffix('.json'))['sha256']:raise ValueError('feature cache changed')
        return joblib.load(path)
    rows=read(pred);records=[]
    family=plan0['family'];hybrid=plan0['variant']=='hibrido';profile=condition['profile'];scale=condition['box_scale']
    for position,row in enumerate(rows):
        item=inputs[row['id']]
        if file_digest(item['path'])!=item['sha256']:raise ValueError('frozen input changed')
        image=cv2.imdecode(np.fromfile(item['path'],np.uint8),cv2.IMREAD_COLOR)
        legacy=np.asarray(row['stages']['proposals'] if hybrid else row['boxes'],float).reshape(-1,4)
        additional=generate_proposals(image,family,profile) if profile else dict(boxes=np.empty((0,4)),areas=np.empty(0))
        boxes=merge_proposals(legacy,additional['boxes']) if profile else legacy.copy()
        legacy_count=len(merge_proposals(legacy,[])) if profile else len(legacy)
        native_labels=None
        if not hybrid:
            native=classic_result(image,plan0['reference']['config'],family)
            actual=np.asarray([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in native.deteccoes],float).reshape(-1,4)
            if not np.array_equal(actual,legacy) or [int(d.classe) for d in native.deteccoes]!=row['labels']:raise ValueError('classic control differs')
            areas={tuple(b):float(getattr(d.medidas,'area_estimada_blob',getattr(d.medidas,'area_pixels',0))) for b,d in zip(legacy,native.deteccoes)}
            for b,a in zip(additional['boxes'],additional['areas']):areas.setdefault(tuple(b),float(a))
            native_labels=classic_labels(np.array([areas[tuple(b)] for b in boxes])*scale**2,plan0['reference'])
            if profile is None and scale==1:native_labels=np.asarray(row['labels'],int)
        boxes=recover_boxes(boxes,image.shape[:2],scale)
        features=describe(image,boxes) if hybrid else np.empty((len(boxes),0))
        truth=np.asarray(row['annotations'],float).reshape(-1,5);labels=assign(boxes,truth)
        ious=overlap(boxes,truth[:,1:]) if len(truth) else np.empty((len(boxes),0))
        matched=np.argmax(ious,axis=1) if len(truth) else np.full(len(boxes),-1)
        matched=np.where(np.isin(labels,[0,1,2]),matched,-1)
        covered=(ious>=.5).any(axis=0) if len(boxes) else np.zeros(len(truth),bool)
        audit=dict(proposals=len(boxes),covered=int(np.sum(covered & np.isin(truth[:,0],[0,2]))),small=int(np.sum(covered & (truth[:,0]==2))),
                   labels={str(c):int(np.sum(labels==c)) for c in (-1,0,1,2,3)},positive_gt_counts={str(i):int(np.sum(matched==i)) for i in set(matched.tolist()) if i>=0})
        records.append(dict(id=row['id'],group=str(row['participant']),participant=str(row['participant']),split='train',frame=row['frame_index'],frame_index=row['frame_index'],
            boxes=boxes,features=features,labels=labels,annotations=truth,matched_gt_id=matched,image_path=row['image_path'],input_path=item['path'],
            fingerprint=key,source_indices=[],target_index=0,proposal_audit=audit,native_labels=native_labels,legacy_count=legacy_count))
        if position%40==0:print('FEATURES',family,plan0['variant'],condition['id'],position+1,flush=True)
    if source_hashes()!=payload['code']:raise ValueError('code changed during feature extraction')
    joblib.dump(records,path);save(path.with_suffix('.json'),dict(sha256=file_digest(path),inputs=payload))
    return records
