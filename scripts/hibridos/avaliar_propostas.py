"""Paired proposal coverage audit; never fits or selects a model."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter
import cv2
import numpy as np
from algoritmos.hibridos import limiarizacao, blobs, watershed
from algoritmos.hibridos.proposals import overlap
from scripts.limiarizacao.hibrido import read_manifest, load_sample

ROOT = Path(__file__).resolve().parents[2]
MODULES = {m.FAMILY: m for m in (limiarizacao, blobs, watershed)}
MODES = ('none', 'polarity', 'local_geometry')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def summarize(rows):
    result = {}
    for mode in MODES:
        selected = [r for r in rows if r['mode'] == mode]
        coverage = {}
        for name, classes in (('individuals', (0,2)), ('small', (2,)), ('regular', (0,))):
            ious = [a['iou'] for r in selected for a in r['annotations'] if a['class'] in classes]
            hits = sum(x >= .5 for x in ious)
            coverage[name] = {'covered':hits, 'total':len(ious), 'fraction':hits/len(ious) if ious else None}
        result[mode] = {'frames':len(selected), 'coverage':coverage,
                        'candidates_per_frame':float(np.mean([r['candidates'] for r in selected])),
                        'seconds_per_frame':float(np.mean([r['seconds'] for r in selected]))}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--algorithm', choices=MODULES, required=True)
    args = parser.parse_args()
    family = args.algorithm
    destination = ROOT/f'resultados/frame-to-frame/{family}_hibrido/diagnostico_propostas'
    destination.mkdir(parents=True, exist_ok=False)
    manifest = ROOT/'scripts/limiarizacao/svm/manifest.json'
    _, entries = read_manifest(manifest)
    entries = [s for s in entries if s['split'] in ('train','validation')]
    frozen = ROOT/f'resultados/frame-to-frame/hibridos_v2/round5/{family}'
    config = json.loads((frozen/'model.json').read_text(encoding='utf-8'))['config']
    protected = [manifest, *frozen.glob('*')]
    protected += [s[k] for s in entries for k in ('image','annotation')]
    hashes = {str(p):digest(p) for p in protected if p.is_file()}
    code = {str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'algoritmos/hibridos').glob('*.py')}
    code[str(Path(__file__).resolve().relative_to(ROOT))] = digest(__file__)
    save(destination/'plan.json', {'family':family,'baseline':config,'modes':MODES,'code':code,
        'iou':.5,'purpose':'Cobertura exploratória das propostas; sem classificação, treino ou seleção.',
        'definition':'Cada anotação é coberta se alguma proposta tem IoU >= 0,50. Não é recall final; não exige pareamento exclusivo.',
        'timing':'Uma execução por condição/quadro, sem I/O; ordem alternada, uma thread OpenCV. Medição aproximada.'})
    cv2.setNumThreads(1)
    rows = []
    module = MODULES[family]
    for index, sample in enumerate(entries):
        image, annotations, _ = load_sample(sample)
        for mode in MODES[index%3:] + MODES[:index%3]:
            start = perf_counter()
            boxes = module.generate_candidates(image, {**config,'recovery':mode})
            elapsed = perf_counter()-start
            targets = np.array([[a.x,a.y,a.largura,a.altura] for a in annotations]).reshape(-1,4)
            best = overlap(boxes, targets).max(axis=0) if len(boxes) else np.zeros(len(targets))
            rows.append({'group':sample['group_id'],'frame':sample['frame'],'split':sample['split'],
                'mode':mode,'candidates':len(boxes),'seconds':elapsed,
                'annotations':[{'class':int(a.classe),'iou':float(iou)} for a,iou in zip(annotations,best)]})
        if index%20 == 0:
            print(f'{family}: {index+1}/{len(entries)}',flush=True)
    save(destination/'frames.json',rows)
    summary = {'by_split':{split:summarize([r for r in rows if r['split']==split]) for split in ('train','validation')},
               'by_participant':{g:summarize([r for r in rows if r['group']==g]) for g in sorted({r['group'] for r in rows})}}
    save(destination/'summary.json',summary)
    assert all(digest(path)==sha for path,sha in hashes.items()), 'protected input changed'
    save(destination/'integrity.json',{'unchanged':True,'hashes':hashes,'code':code})
    print(json.dumps(summary['by_split'],ensure_ascii=False),flush=True)


if __name__ == '__main__':
    main()
