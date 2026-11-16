"""Select a conservative recovery filter on training only; audit once afterward."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter
import cv2
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed
from algoritmos.hibridos.filtragem import filter_candidates
from algoritmos.hibridos.proposals import overlap
from scripts.limiarizacao.hibrido import read_manifest, load_sample

ROOT=Path(__file__).resolve().parents[2]
MODULES={m.FAMILY:m for m in (limiarizacao,blobs,watershed)}
PROFILES={
    'raw':None,
    'dedup95':{'iou':.95},
    'dedup85':{'iou':.85},
    'shape':{'iou':.85,'min_side':6,'max_aspect':3},
    'contrast01':{'iou':.85,'min_side':6,'max_aspect':3,'min_contrast':.01},
    'contrast02':{'iou':.85,'min_side':6,'max_aspect':3,'min_contrast':.02},
    'contrast04':{'iou':.85,'min_side':6,'max_aspect':3,'min_contrast':.04},
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def coverage(boxes,targets):
    return overlap(boxes,targets).max(axis=0) if len(boxes) else np.zeros(len(targets))


def summarize(rows):
    result={}
    for name in dict.fromkeys(r['profile'] for r in rows):
        selected=[r for r in rows if r['profile']==name]
        metrics={}
        for label,classes in [('individuals',(0,2)),('small',(2,)),('regular',(0,))]:
            annotations=[a for r in selected for a in r['annotations'] if a['class'] in classes]
            metrics[label]={'total':len(annotations),'covered':sum(a['iou']>=.5 for a in annotations),
                'lost_vs_raw':sum(a['raw_iou']>=.5 and a['iou']<.5 for a in annotations)}
        result[name]={'frames':len(selected),'coverage':metrics,
            'candidates_per_frame':float(np.mean([r['candidates'] for r in selected])),
            'generation_seconds':float(np.mean([r['generation_seconds'] for r in selected])),
            'filter_seconds':float(np.mean([r['filter_seconds'] for r in selected]))}
    return result


def choose_training(rows):
    if any(r['split']!='train' for r in rows):
        raise ValueError('selection accepts training records only')
    summaries=summarize(rows)
    eligible=[name for name,item in summaries.items() if item['coverage']['individuals']['lost_vs_raw']==0]
    return min(eligible,key=lambda name:(summaries[name]['candidates_per_frame'],list(PROFILES).index(name)))


def main(family):
    directory=ROOT/f'resultados/frame-to-frame/{family}_hibrido/diagnostico_filtragem'
    directory.mkdir(parents=True,exist_ok=False)
    (directory/'cache').mkdir()
    from zipfile import ZipFile, ZIP_DEFLATED
    files=[*list((ROOT/'algoritmos/hibridos').glob('*.py')),Path(__file__).resolve()]
    code={str(p.relative_to(ROOT)):digest(p) for p in files}
    archives = {}
    for category, prefix in [('algoritmos', 'algoritmos/hibridos/historico'), ('scripts', 'scripts/historico')]:
        destination = ROOT/prefix/f'{family}_diagnostico_filtragem.zip'
        destination.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(destination, 'x', ZIP_DEFLATED) as archive:
            for path in files:
                if path.relative_to(ROOT).parts[0] == category:
                    archive.writestr(path.relative_to(ROOT).as_posix(), path.read_bytes())
        archives[category] = {'path': str(destination.relative_to(ROOT)), 'sha256': digest(destination)}
    write(directory/'codigo_arquivado.json', archives)
    manifest=ROOT/'scripts/limiarizacao/svm/manifest.json'
    _,samples=read_manifest(manifest)
    samples=[s for s in samples if s['split'] in ('train','validation')]
    frozen=ROOT/f'resultados/frame-to-frame/hibridos_v2/round5/{family}'
    config=json.loads((frozen/'model.json').read_text(encoding='utf-8'))['config']
    protected=[manifest,*frozen.glob('*'),*[s[k] for s in samples for k in ('image','annotation')]]
    hashes={str(p):digest(p) for p in protected if p.is_file()}
    previous=json.loads((directory.parent/'diagnostico_propostas/frames.json').read_text(encoding='utf-8'))
    previous={(r['group'],r['frame']):r for r in previous if r['mode']=='local_geometry'}
    write(directory/'plan.json',{'family':family,'profiles':PROFILES,'baseline':config,'code':code,
        'selection':'Menor quantidade média de propostas sem perder nenhuma anotação individual coberta no treino. Empate: ordem dos perfis.',
        'validation':'Somente raw e perfil escolhido; painel previamente observado, sem reajuste posterior.',
        'timing':'Geração medida uma vez por imagem, filtro separadamente; não inclui atributos ou SVM.',
        'iou':.5,'train_frames':sum(s['split']=='train' for s in samples)})
    cv2.setNumThreads(1)
    rows=[]; chosen=None
    for split in ('train','validation'):
        entries=[s for s in samples if s['split']==split]
        names=list(PROFILES) if split=='train' else list(dict.fromkeys(['raw',chosen]))
        for index,sample in enumerate(entries):
            image,annotations,_=load_sample(sample)
            module=MODULES[family]
            baseline=module.generate_candidates(image,config)
            start=perf_counter()
            raw=module.generate_candidates(image,{**config,'recovery':'local_geometry'})
            generation=perf_counter()-start
            targets=np.array([[a.x,a.y,a.largura,a.altura] for a in annotations]).reshape(-1,4)
            raw_ious=coverage(raw,targets)
            reference=previous[sample['group_id'],sample['frame']]
            assert len(raw)==reference['candidates']
            np.testing.assert_allclose(raw_ious,[a['iou'] for a in reference['annotations']],rtol=0,atol=1e-12)
            np.savez_compressed(directory/'cache'/f"{sample['group_id']}_{sample['frame']}.npz",raw=raw,baseline=baseline)
            for name in names:
                start=perf_counter()
                boxes=raw if name=='raw' else filter_candidates(image,raw,baseline,PROFILES[name])
                elapsed=perf_counter()-start
                ious=raw_ious if name=='raw' else coverage(boxes,targets)
                rows.append({'group':sample['group_id'],'frame':sample['frame'],'split':split,'profile':name,
                    'candidates':len(boxes),'generation_seconds':generation,'filter_seconds':elapsed,
                    'annotations':[{'class':int(a.classe),'raw_iou':float(r),'iou':float(v)}
                                   for a,r,v in zip(annotations,raw_ious,ious)]})
            if index%20==0:
                print(f'{family} {split}: {index+1}/{len(entries)}',flush=True)
        if split=='train':
            chosen=choose_training(rows)
            write(directory/'training_selection.json',{'profile':chosen,'filter':PROFILES[chosen],
                'summary':summarize(rows),'selected_before_validation':True,
                'config':{**config,'recovery':'local_geometry',**({'recovery_filter':PROFILES[chosen]} if chosen!='raw' else {})}})
            print(f'{family}: training choice {chosen}',flush=True)
            write(directory/'training_frames.json',rows)
    write(directory/'frames.json',rows)
    summary={'chosen':chosen,'by_split':{s:summarize([r for r in rows if r['split']==s]) for s in ('train','validation')},
        'by_participant':{g:summarize([r for r in rows if r['group']==g]) for g in sorted({r['group'] for r in rows})}}
    write(directory/'summary.json',summary)
    assert all(digest(p)==sha for p,sha in hashes.items())
    assert all(digest(ROOT/p)==sha for p,sha in code.items())
    write(directory/'integrity.json',{'unchanged':True,'protected':hashes,'code':code,
        'cache':{p.name:digest(p) for p in (directory/'cache').glob('*.npz')}})
    print(json.dumps(summary['by_split']['validation']),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--algorithm',choices=MODULES,required=True)
    main(parser.parse_args().algorithm)
