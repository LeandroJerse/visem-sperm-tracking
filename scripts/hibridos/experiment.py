"""Reproducible hybrid experiments, with immutable manifests and saved predictions."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import cv2
import joblib
import numpy as np

from algoritmos.hibridos.proposals import classic, generate
from algoritmos.hibridos.features import describe, assign
from scripts.analise.avaliacao_deteccao import Objeto
from scripts.analise.avaliacao_individuos import avaliar, agregar
from scripts.limiarizacao.hibrido import read_manifest, load_sample

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'resultados/frame-to-frame/hibridos_v2'
FAMILIES = ('limiarizacao', 'blobs', 'watershed')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def code_hashes():
    paths = list((ROOT/'algoritmos/hibridos').glob('*.py'))
    paths += list((ROOT/'algoritmos/classicos').glob('*.py'))
    paths += [ROOT/'scripts/analise/avaliacao_deteccao.py', ROOT/'scripts/analise/avaliacao_individuos.py',
              ROOT/'scripts/limiarizacao/hibrido.py', ROOT/'scripts/limiarizacao/inspecionar_imagem.py']
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def samples():
    _, entries = read_manifest(ROOT/'scripts/limiarizacao/svm/manifest.json')
    return entries


def annotation_array(annotations):
    return np.array([[a.classe, a.x, a.y, a.largura, a.altura] for a in annotations], float).reshape(-1, 5)


def objects(boxes, labels):
    return [Objeto(i, int(c), *map(float, box)) for i, (box, c) in enumerate(zip(boxes, labels))]


def result_arrays(result):
    return (np.array([[d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura]
                      for d in result.deteccoes], float).reshape(-1, 4),
            np.array([int(d.classe) for d in result.deteccoes]))


def summarize(rows):
    return {'aggregate': agregar([r['evaluation'] for r in rows]),
            'by_video': {v: agregar([r['evaluation'] for r in rows if r['video_id'] == v])
                         for v in sorted({r['video_id'] for r in rows})},
            'seconds': sum(r.get('seconds', 0) for r in rows)}


def evaluation_row(sample, annotations, boxes, labels, seconds=0):
    return {'video_id': sample['video_id'], 'frame': sample['frame'], 'seconds': seconds,
            'boxes': np.asarray(boxes).tolist(), 'labels': np.asarray(labels).tolist(),
            'evaluation': avaliar(annotations, objects(boxes, labels))}


def baseline_items():
    return {f: read(ROOT/f'scripts/{f}/videos/plano_final.json')['configuracoes'] for f in FAMILIES}


def prepare_round0():
    directory = OUT/'round0'; directory.mkdir(parents=True, exist_ok=False)
    entries = samples(); provenance = []; counts = defaultdict(Counter); sizes = []
    for sample in entries:
        _, annotations, source = load_sample(sample)
        provenance.append(source)
        counts[sample['group_id']].update(str(a.classe) for a in annotations)
        if sample['split'] == 'train':
            sizes.extend([[a.classe, a.largura, a.altura] for a in annotations])
    write(directory/'manifest.json', {'sources': provenance, 'counts': dict(counts),
          'exposure': 'Desenvolvimento previamente observado; seleção e final excluídos.',
          'training_size_quantiles': {str(c): np.quantile(np.array([s[1:] for s in sizes if s[0] == c]),
                                                         [.1, .5, .9], axis=0).tolist() for c in (0,1,2)}})
    items = baseline_items()
    write(directory/'plan.json', {'configurations': items, 'code': code_hashes(),
          'purpose': 'Referências clássicas congeladas no mesmo painel de desenvolvimento.'})
    summaries = []
    for family in FAMILIES:
        for item in items[family]:
            rows = []
            for sample in entries:
                if sample['split'] != 'validation': continue
                image, annotations, _ = load_sample(sample)
                start = time.perf_counter(); result = classic(image, family, item)
                boxes, labels = result_arrays(result)
                rows.append(evaluation_row(sample, annotations, boxes, labels, time.perf_counter()-start))
            summary = {'family': family, 'id': item['id'], **summarize(rows)}
            write(directory/family/item['id']/'predictions.json', rows)
            write(directory/family/item['id']/'summary.json', summary)
            summaries.append(summary)
            print(f"baseline {family}/{item['id']} F1={summary['aggregate']['por_grupo']['individuos']['f1']:.4f}", flush=True)
    write(directory/'summary.json', {'round': 0, 'results': summaries})
    write(directory/'integrity.json', {'inputs': {s[k]: digest(s[k]) for s in provenance for k in ('image','annotation')},
                                      'code': code_hashes()})


def configurations():
    # Limited hypothesis set fixed before looking at v2 validation results.
    configs = []
    for family in FAMILIES:
        if family == 'blobs':
            variants = [{'method': 'dog', 'response': .03, 'margin': 5},
                        {'method': 'log', 'response': .03, 'margin': 5},
                        {'method': 'dog', 'response': .02, 'margin': 5, 'contrast': 'clahe'},
                        {'method': 'dog', 'response': .03, 'margin': 3, 'dark': True}]
        else:
            variants = [{'method': 'otsu', 'offset': -10, 'margin': 3},
                        {'method': 'adaptive', 'offset': -7, 'margin': 3},
                        {'method': 'otsu', 'offset': 0, 'background': True, 'margin': 3},
                        {'method': 'sauvola', 'margin': 3}]
        configs.extend([{'family': family, 'id': f'c{i+1:02}', **v} for i, v in enumerate(variants)])
        # Historical selection leader is a proposal control, not selected using this validation panel.
        configs.append({'family': family, 'id': 'control', 'classic': baseline_items()[family][0]})
    return configs


def proposal_boxes(image, config):
    return result_arrays(classic(image, config['family'], config['classic']))[0] if 'classic' in config else generate(image, config)


def extract(config, entries=None):
    entries = samples() if entries is None else entries
    signature = {'config': config, 'code': {k:v for k,v in code_hashes().items() if not k.endswith('learning.py')},
                 'extractor': digest(Path(__file__)),
                 'sources': [{**{k: str(v) for k,v in s.items()}, 'image_sha': digest(s['image']),
                              'annotation_sha': digest(s['annotation'])} for s in entries]}
    key = hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest()
    directory = OUT/'cache'/key
    if (directory/'complete.json').exists():
        if read(directory/'complete.json')['sha256'] != digest(directory/'records.joblib'):
            raise ValueError('cache corruption')
        return joblib.load(directory/'records.joblib'), key
    directory.mkdir(parents=True, exist_ok=True)
    records = []
    for i, sample in enumerate(entries):
        image, annotations, _ = load_sample(sample)
        start = time.perf_counter(); boxes = proposal_boxes(image, config)
        features = describe(image, boxes)
        ann = annotation_array(annotations)
        labels = assign(boxes, ann)
        # Unmatched structure is not trusted background. Keep only smooth patches.
        labels[(labels == 3) & ((features[:,5] > .015) | (features[:,14] > .012))] = -1
        extra = np.empty((0,308))
        if sample['split'] == 'train':
            extra_boxes = smooth_negative_boxes(image, ann)
            extra = describe(image, extra_boxes)
        records.append({'video_id': sample['video_id'], 'group': sample['group_id'], 'frame': sample['frame'],
                        'split': sample['split'], 'boxes': boxes, 'features': features,
                        'labels': labels, 'annotations': ann, 'extra_negatives': extra,
                        'seconds': time.perf_counter()-start})
        if i % 30 == 0: print(f"extract {config['family']}/{config['id']} {i}/{len(entries)}", flush=True)
    joblib.dump(records, directory/'records.joblib', compress=3)
    write(directory/'signature.json', signature)
    write(directory/'complete.json', {'sha256': digest(directory/'records.joblib')})
    return records, key


def smooth_negative_boxes(image, annotations):
    from algoritmos.hibridos.proposals import gray
    source = gray(image)
    boxes = np.array([[x,y,20,20] for y in range(0,source.shape[0]-20,24)
                      for x in range(0,source.shape[1]-20,24)],float).reshape(-1,4)
    labels = assign(boxes, annotations)
    accepted = []
    for box in boxes[labels == 3]:
        x,y,w,h = map(int,box); patch = source[y:y+h,x:x+w].astype(float)/255
        if patch.std() <= .015 and np.hypot(*np.gradient(patch)).mean() <= .012:
            accepted.append(box)
    if len(accepted) > 40:
        chosen = np.random.default_rng(42).choice(len(accepted),40,replace=False)
        accepted = np.array(accepted)[chosen]
    return np.array(accepted).reshape(-1,4)


def audit():
    from PIL import Image, ImageDraw
    entries = [s for s in samples() if s['split'] == 'train' and s['frame'] in (0, 700)]
    config = {'family': 'blobs', 'id': 'audit', 'method': 'dog', 'margin': 5}
    tile = Image.new('RGB', (8*150, 8*125), 'white'); draw = ImageDraw.Draw(tile)
    selected = []; index = 0
    for sample in entries:
        image, annotations, _ = load_sample(sample)
        boxes = proposal_boxes(image, config); labels = assign(boxes, annotation_array(annotations))
        negatives = np.flatnonzero(labels == 3)
        rng = np.random.default_rng(42+int(sample['video_id'])+sample['frame'])
        for j in rng.choice(negatives, min(4,len(negatives)), replace=False):
            x,y,w,h = map(int, boxes[j]); margin = 14
            patch = image[max(0,y-margin):y+h+margin,max(0,x-margin):x+w+margin]
            patch = cv2.cvtColor(patch, cv2.COLOR_BGR2RGB) if patch.ndim == 3 else cv2.cvtColor(patch,cv2.COLOR_GRAY2RGB)
            picture = Image.fromarray(patch); picture.thumbnail((145,95))
            col,row = index%8,index//8
            tile.paste(picture,(col*150,row*125+25))
            draw.text((col*150+2,row*125+3),f"{index}: {sample['video_id']}/{sample['frame']}",fill='black')
            selected.append({'index': index, 'video': sample['video_id'],'frame':sample['frame'],'box':boxes[j].tolist()})
            index += 1
            if index == 64: break
        if index == 64: break
    tile.save(OUT/'round0/negative_audit.png')
    write(OUT/'round0/negative_audit.json', selected)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['round0','audit','extract'])
    parser.add_argument('--historical',action='store_true')
    args = parser.parse_args()
    if not args.historical:parser.error('Historical combined batch only; not the active independent architecture')
    if args.action == 'round0':
        prepare_round0();audit()
        from scripts.analise.relatorio_hibridos_v2 import generate_report
        generate_report(OUT/'round0')
    elif args.action == 'audit': audit()
    else:
        write(OUT/'candidate_plan.json', configurations())
        for config in configurations(): extract(config)
