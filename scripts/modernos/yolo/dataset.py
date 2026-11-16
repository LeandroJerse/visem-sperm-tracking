"""Immutable-source derivative dataset with participant-level partitions."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import cv2
from scripts.temporais.inventario import PARTITIONS, read_annotations

ROOT=Path(__file__).resolve().parents[3]
INVENTORY=ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json'
OUTPUT=ROOT/'resultados/datasets/yolo_individuos/cycle_20261026'


def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path,data):
    Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')


def convert_labels(rows):
    result=[]
    for c,x,y,w,h in rows:
        if c not in (0,1,2) or not all(math.isfinite(v) for v in (x,y,w,h)) or not 0<w<=1 or not 0<h<=1 or min(x-w/2,y-h/2)<-1e-6 or max(x+w/2,y+h/2)>1+1e-6:
            raise ValueError('invalid source annotation')
        if c in (0,2):result.append([0,x,y,w,h])
    return result


def validate_partition(participant,split):
    if split not in PARTITIONS or str(participant) not in PARTITIONS[split]:
        raise ValueError('participant outside fixed split')


def verify_artifacts(files):
    for path,expected in files.items():
        if digest(path)!=expected:raise ValueError('artifact changed: '+str(path))


def annotated_indices(directory,participant,frame_count):
    requested=sorted(set(range(0,frame_count,10))|{frame_count-1})
    selected=[i for i in requested if (Path(directory)/f'{participant}_frame_{i}.txt').is_file()]
    return selected, sorted(set(requested)-set(selected))


def prepare():
    if (OUTPUT/'manifesto.json').exists():
        manifest=read(OUTPUT/'manifesto.json')
        verify_artifacts(manifest['sources']);verify_artifacts(manifest['artifacts'])
        print('DATASET VERIFIED',manifest['counts'],flush=True);return
    OUTPUT.mkdir(parents=True,exist_ok=True)
    sources={str(INVENTORY):digest(INVENTORY)};artifacts={};samples=[];exclusions=[]
    inventory=read(INVENTORY)
    for video in inventory['videos']:
        split=video['split'];participant=video['participant']
        if split not in ('train','validation'):continue
        validate_partition(participant,split)
        path=Path(video['video_path']);sources[str(path)]=video['video_sha256']
        verify_artifacts({str(path):video['video_sha256']})
        selected,missing=annotated_indices(path.parent/'labels',participant,video['frame_count'])
        if not selected:raise ValueError('no annotated frames for participant')
        exclusions.extend(dict(participant=participant,frame_index=i,reason='missing_annotation_not_background') for i in missing)
        selected=set(selected)
        target_split='val' if split=='validation' else 'train'
        for folder in ('images','labels'):(OUTPUT/folder/target_split).mkdir(parents=True,exist_ok=True)
        capture=cv2.VideoCapture(str(path));count=0
        try:
            while True:
                ok,image=capture.read()
                if not ok:break
                frame=count;count+=1
                if frame not in selected:continue
                annotation=path.parent/'labels'/f'{participant}_frame_{frame}.txt'
                original=read_annotations(annotation);converted=convert_labels(original)
                source_hash=digest(annotation);sources[str(annotation)]=source_hash
                stem=f'{participant}_frame_{frame}'
                image_path=OUTPUT/'images'/target_split/(stem+'.png')
                label_path=OUTPUT/'labels'/target_split/(stem+'.txt')
                ok,encoded=cv2.imencode('.png',image)
                if not ok:raise ValueError('image encoding failed')
                encoded.tofile(image_path)
                label_path.write_text('\n'.join(' '.join(map(str,row)) for row in converted),encoding='utf-8')
                artifacts[str(image_path)]=digest(image_path);artifacts[str(label_path)]=digest(label_path)
                h,w=image.shape[:2]
                samples.append(dict(id=f'{participant}:{frame}',participant=participant,split=split,
                    frame_index=frame,image_path=str(image_path),label_path=str(label_path),
                    annotation_path=str(annotation),width=w,height=h,
                    original_counts=dict(Counter(str(r[0]) for r in original))))
            if count!=video['frame_count']:raise ValueError('incomplete video decoding')
        finally:capture.release()
        print('DATASET',participant,target_split,count,flush=True)
    yaml_path=OUTPUT/'data.yaml'
    yaml_path.write_text(f'path: {json.dumps(OUTPUT.as_posix())}\ntrain: images/train\nval: images/val\nnames:\n  0: individuo\n',encoding='utf-8')
    artifacts[str(yaml_path)]=digest(yaml_path)
    verify_artifacts(sources)
    manifest=dict(schema=1,status='prepared',stride=10,sources=sources,artifacts=artifacts,
                  samples=samples,counts=dict(Counter(s['split'] for s in samples)),
                  mapping={'0':0,'2':0,'1':None},exclusions=exclusions,class_one_policy='Non-target visible background; no ignore mask.',
                  evaluation_inventory=str(INVENTORY),historically_exposed=True)
    save(OUTPUT/'manifesto.json',manifest)
    print('PREPARED',manifest['counts'],flush=True)


if __name__=='__main__':
    argparse.ArgumentParser(description=__doc__).parse_args();prepare()
