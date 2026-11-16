"""Researcher-triggered YOLO baseline; never evaluates the final partition."""
import argparse
import importlib.metadata
from datetime import datetime,timezone
from pathlib import Path
from scripts.modernos.yolo.dataset import ROOT,OUTPUT,read,save,digest,verify_artifacts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    manifest=read(OUTPUT/'manifesto.json')
    verify_artifacts(manifest['sources']);verify_artifacts(manifest['artifacts'])
    import torch
    from ultralytics import YOLO, settings
    if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable: install the pinned CUDA environment first')
    print('GPU',torch.cuda.get_device_name(0),'dataset',manifest['counts'],flush=True)
    if args.check:return
    pretrained=ROOT/'algoritmos/modernos/yolo/pretreinados'
    pretrained.mkdir(parents=True,exist_ok=True)
    settings.update({'weights_dir':str(pretrained)})
    from ultralytics.utils.downloads import attempt_download_asset
    # AMP may inspect the nano reference internally; keep both weights in algorithms.
    for name in ('yolo11s.pt','yolo11n.pt'):attempt_download_asset(pretrained/name)
    batch='batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory=ROOT/'algoritmos/modernos/yolo/modelos/round0'/batch
    directory.mkdir(parents=True)
    config=dict(data=str(OUTPUT/'data.yaml'),epochs=300,patience=50,imgsz=1024,batch=4,
        workers=0,device=0,seed=42,deterministic=True,optimizer='AdamW',lr0=.001,
        mosaic=0.,mixup=0.,copy_paste=0.,scale=.2,translate=.1,fliplr=.5,flipud=.5,
        hsv_h=0.,hsv_s=0.,hsv_v=.1,cache=False,amp=True,plots=True,save=True,
        project=str(directory),name='treino',exist_ok=False)
    code={str(p):digest(p) for folder in ('algoritmos/modernos/yolo','scripts/modernos/yolo') for p in (ROOT/folder).glob('*.py')}
    save(directory/'plano.json',dict(model='yolo11s.pt',config=config,code=code,
        dataset_sha256=digest(OUTPUT/'manifesto.json'),
        packages={name:importlib.metadata.version(name) for name in ('torch','torchvision','ultralytics')},
        objective='Grouped individuals 0/2 F1 via project evaluator; library mAP for checkpoint selection only',
        final_used=False))
    try:
        model=YOLO(pretrained/'yolo11s.pt')
        source=Path(model.ckpt_path)
        save(directory/'pretreino.json',dict(path=str(source.resolve()),sha256=digest(source)))
        model.train(**config)
        save(directory/'execucao.json',dict(status='trained_pending_project_selection',
             weights=str(directory/'treino/weights/best.pt')))
    except Exception as error:
        save(directory/'execucao.json',dict(status='failed',error=repr(error)));raise
    print('Treino concluído. Seleção pelo F1 do projeto ainda necessária:',directory,flush=True)


if __name__=='__main__':main()
