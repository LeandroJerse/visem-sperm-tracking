"""Trusted local hybrid models: verify artifact and inference code before loading."""
import argparse
from pathlib import Path
import json
import hashlib
import cv2
import numpy as np
import joblib
from algoritmos.hibridos.features import describe
from algoritmos.hibridos.learning import predict_record
from scripts.hibridos.experiment import ROOT, proposal_boxes
from algoritmos.hibridos.proposals import suppress, overlap


def load_model(directory):
    import sklearn, skimage
    directory=Path(directory)
    metadata=json.loads((directory/'model.json').read_text(encoding='utf-8'))
    artifact=directory/'model.joblib'
    if hashlib.sha256(artifact.read_bytes()).hexdigest()!=metadata['sha256']:
        raise ValueError('model artifact hash mismatch')
    versions={'numpy':np.__version__,'sklearn':sklearn.__version__,'skimage':skimage.__version__,'opencv':cv2.__version__}
    if 'versions' in metadata and metadata['versions']!=versions:
        raise ValueError('model dependency versions differ')
    for name,expected in metadata['code'].items():
        if name.startswith('algoritmos/') and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
            raise ValueError(f'inference code changed: {name}')
    # joblib is pickle-based: only load artifacts produced in this trusted project.
    model=joblib.load(artifact)
    if model['config']!=metadata['config'] or model['groups']!=metadata['groups']:
        raise ValueError('model metadata mismatch')
    return model


def predict(image,model):
    boxes=proposal_boxes(image,model['config'])
    record={'boxes':boxes,'features':describe(image,boxes)}
    return predict_record(record,model,model['threshold'])


def combine(outputs, recipe):
    boxes=[];labels=[];owners=[];scores=[]
    priorities=recipe['priorities']
    for rank,family in enumerate(priorities):
        candidate_boxes,candidate_labels,_=outputs[family]
        boxes.extend(candidate_boxes);labels.extend(candidate_labels)
        owners.extend([rank]*len(candidate_boxes));scores.extend([len(priorities)-rank]*len(candidate_boxes))
    boxes=np.array(boxes,float).reshape(-1,4);labels=np.array(labels,int)
    owners=np.array(owners,int);scores=np.array(scores,float);keep=[]
    for group in ((0,2),(1,)):
        subset=np.flatnonzero(np.isin(labels,group))
        if recipe['minimum_support']>1 and len(subset):
            intersections=overlap(boxes[subset],boxes[subset])>=.3
            support=np.array([len(set(owners[subset[row]])) for row in intersections])
            subset=subset[support>=recipe['minimum_support']]
        keep.extend(subset[suppress(boxes[subset],scores[subset],recipe['nms'])].tolist())
    keep=np.array(sorted(keep),int)
    return boxes[keep],labels[keep],scores[keep]


def load_ensemble(directory):
    directory=Path(directory);recipe=json.loads((directory/'fusion.json').read_text(encoding='utf-8'))
    models={}
    for family in recipe['priorities']:
        target=directory.parent/family
        if family not in ('limiarizacao','blobs','watershed'):raise ValueError('unknown ensemble member')
        if hashlib.sha256((target/'model.joblib').read_bytes()).hexdigest()!=recipe['model_sha256'][family]:
            raise ValueError('ensemble member changed')
        models[family]=load_model(target)
    return models,recipe


def predict_ensemble(image, models, recipe):
    return combine({family:predict(image,model) for family,model in models.items()},recipe)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,required=True)
    parser.add_argument('--image',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists(): raise FileExistsError(args.out)
    image=cv2.imdecode(np.frombuffer(args.image.read_bytes(),np.uint8),cv2.IMREAD_COLOR)
    if image is None: raise ValueError('image decode failed')
    ensemble=(args.model/'fusion.json').exists()
    boxes,labels,scores=(predict_ensemble(image,*load_ensemble(args.model)) if ensemble
                         else predict(image,load_model(args.model)))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps({'boxes':boxes.tolist(),'classes':labels.tolist(),'scores':scores.tolist(),
                                    'score_kind':'family_priority' if ensemble else 'svm_margin'},indent=2),encoding='utf-8')


if __name__=='__main__':main()
