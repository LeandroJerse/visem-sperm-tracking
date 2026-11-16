"""Verified streaming, frozen candidates and playable side-by-side videos."""
from collections import OrderedDict
from pathlib import Path
import cv2,numpy as np,imageio_ffmpeg
from algoritmos.temporal.agregacao import window_indices,validate_config
from scripts.temporais.frames import file_digest,probe_video
from scripts.temporais.planos import save
from scripts.analise.imagens_temporais import comparison


def select_video_candidates(plan,image_results):
    if plan['split']!='selection':raise ValueError('selection cannot use final panel')
    candidates=image_results['trials']
    control=next((t for t in candidates if t['id']=='k1'),None)
    temporal=[t for t in candidates if t['condition']['k']>1]
    if control is None or not temporal:raise ValueError('paired candidates missing')
    best=min(temporal,key=lambda t:(-(t['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0),t['condition']['k'],t['id']))
    return dict(control=control['condition'],temporal=best['condition'])


def freeze_selection(selection_results,references):
    if selection_results['split']!='selection':raise ValueError('cannot freeze using final data')
    rows=selection_results['trials']
    if not any(r['id']=='k1' for r in rows):raise ValueError('missing baseline')
    best=min(rows,key=lambda r:(-(r['summary']['aggregate']['por_grupo']['individuos']['f1'] or 0),r['id']!='k1',r['id']))
    for ref in references.values():
        if 'model_file' in ref and file_digest(ref['model_file'])!=ref['model_sha256']:raise ValueError('model changed before freeze')
    return dict(winner=best['id'],references=references,conditions=[validate_config(r['condition']) for r in rows],criterion='grouped_individuals_0_2',split='selection',no_further_tuning=True)


def stream_windows(video,k):
    path=Path(video['video_path']);metadata=probe_video(path)
    if file_digest(path)!=video['video_sha256']:raise ValueError('video content changed')
    for key,value in metadata.items():
        if key in video and not np.isclose(video[key],value):raise ValueError('video metadata changed')
    capture=cv2.VideoCapture(str(path));frames=OrderedDict();decoded=0
    try:
        for target in range(metadata['frame_count']):
            indices=window_indices(target,metadata['frame_count'],k)
            while decoded<=indices[-1]:
                ok,frame=capture.read()
                if not ok:raise ValueError('truncated video')
                if frame.shape!=(metadata['height'],metadata['width'],3):raise ValueError('geometry changed')
                frames[decoded]=frame;decoded+=1
                while len(frames)>k:frames.popitem(last=False)
            yield target,[frames[i] for i in indices],indices.index(target),indices
        ok,_=capture.read()
        if ok:raise ValueError('unexpected extra frame')
    finally:capture.release()
    if file_digest(path)!=video['video_sha256']:raise ValueError('video changed during decoding')


class PlayableWriter:
    def __init__(self,destination,size,fps):
        self.destination=Path(destination);self.partial=self.destination.with_name(self.destination.stem+'.partial.mp4')
        self.destination.parent.mkdir(parents=True,exist_ok=True)
        if self.destination.exists():raise ValueError('video already exists')
        self.size=size;self.fps=fps;self.count=0
        self.writer=imageio_ffmpeg.write_frames(str(self.partial),size,fps=fps,codec='libx264',pix_fmt_in='rgb24',pix_fmt_out='yuv420p',macro_block_size=1,output_params=['-crf','23','-preset','fast','-threads','2','-movflags','+faststart'])
        self.writer.send(None)
    def add(self,image):
        if (image.shape[1],image.shape[0])!=self.size:raise ValueError('writer geometry mismatch')
        self.writer.send(cv2.cvtColor(image,cv2.COLOR_BGR2RGB));self.count+=1
    def close(self,expected):
        self.writer.close()
        if self.count!=expected:raise ValueError('incomplete output video')
        metadata=probe_video(self.partial)
        if metadata['frame_count']!=expected or not np.isclose(metadata['fps'],self.fps,rtol=.001):raise ValueError('encoded count/fps mismatch')
        # Verify actual sequential decodability, including the last frame.
        capture=cv2.VideoCapture(str(self.partial));decoded=0
        try:
            while True:
                ok,frame=capture.read()
                if not ok:break
                if (frame.shape[1],frame.shape[0])!=self.size:raise ValueError('encoded geometry mismatch')
                decoded+=1
        finally:capture.release()
        if decoded!=expected:raise ValueError('encoded stream truncated')
        self.partial.replace(self.destination)
        result=dict(path=str(self.destination),frames=decoded,fps=self.fps,encoder='libx264',sha256=file_digest(self.destination))
        save(self.destination.with_suffix('.json'),result);return result


def render_video(plan,predictions_path,destination):
    from scripts.temporais.planos import read
    rows=read(predictions_path);video=plan['video'];metadata=probe_video(video['video_path'])
    if len(rows)!=metadata['frame_count'] or [r['frame_index'] for r in rows]!=list(range(len(rows))):raise ValueError('prediction frames mismatch')
    writer=PlayableWriter(destination,(metadata['width']*2,metadata['height']+36),metadata['fps'])
    for index,frames,local,_ in stream_windows(video,1):writer.add(comparison(frames[local],rows[index],f'{plan["id"]} quadro {index}'))
    return writer.close(len(rows))
