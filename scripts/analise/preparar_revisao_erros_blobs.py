"""Build an extensive, training-only human review from saved OOF predictions."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODELS = ('r5c01', 'r5c07', 'r5c02')
STRATA = {
    'small_recovered': ('Pequeno recuperado por RBF', 8),
    'fn_small': ('Pequeno perdido pela base', 8),
    'fp_hog': ('FP adicional RBF HOG', 8),
    'fp_compact': ('FP adicional RBF compacto', 8),
    'fn_normal': ('Normal perdido pela base', 8),
    'fp_base': ('FP da base', 8),
    'tp_control': ('Acerto normal de referência', 4),
}
OBJECTS = {'pending', 'individual', 'artifact', 'aggregate', 'uncertain'}
ISSUES = {'pending', 'adequate', 'misaligned', 'duplicate', 'missed', 'missing_annotation', 'uncertain'}


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path, value): Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def box_iou(a, b):
    intersection = max(0, min(a[0]+a[2], b[0]+b[2])-max(a[0], b[0])) * max(0, min(a[1]+a[3], b[1]+b[3])-max(a[1], b[1]))
    return intersection / (a[2]*a[3]+b[2]*b[3]-intersection)


def validate_rows(rows, samples):
    reference = None
    for records in rows.values():
        keys = [(r['video_id'], r['frame']) for r in records]
        if len(keys) != len(set(keys)): raise ValueError('duplicate frame')
        identity = {}
        for key, row in zip(keys, records):
            if key not in samples or samples[key]['split'] != 'train':
                raise ValueError('review accepts training participants only')
            identity[key] = (row['annotations'], row['evaluation']['criterios'])
        if reference is not None and identity != reference:
            raise ValueError('frames, annotations or evaluation criteria differ')
        reference = identity


def select_cases(candidates):
    """Fixed quotas, frame round-robin, maximum two/frame/stratum; no replacement."""
    selected = []
    rng = random.Random(42)
    for participant in sorted({c['participant'] for c in candidates}):
        used = defaultdict(list)
        for stratum, (_, quota) in STRATA.items():
            by_frame = defaultdict(list)
            pool = sorted((c for c in candidates if c['participant'] == participant and c['stratum'] == stratum),
                          key=lambda c: (c['video'], c['frame'], c['model'], c['index']))
            for c in pool: by_frame[(c['video'], c['frame'])].append(c)
            frames = sorted(by_frame)
            rng.shuffle(frames)
            for values in by_frame.values(): rng.shuffle(values)
            count = 0
            for _ in range(2):
                for key in frames:
                    if count >= quota: break
                    while by_frame[key]:
                        candidate = by_frame[key].pop()
                        if any(box_iou(candidate['box'], b) >= .5 for b in used[key]): continue
                        selected.append(dict(candidate));used[key].append(candidate['box']);count += 1
                        break
    return selected


def validate_answers(payload, manifest):
    if payload.get('version') != 1 or payload.get('dataset_id') != manifest['dataset_id']:
        raise ValueError('wrong review dataset or version')
    if not isinstance(payload.get('reviewer'), str) or not payload['reviewer'].strip():
        raise ValueError('reviewer required')
    answers = payload.get('answers')
    if not isinstance(answers, dict) or set(answers) != {c['id'] for c in manifest['cases']}:
        raise ValueError('answers must contain exactly the known case IDs')
    complete = 0
    for answer in answers.values():
        if not isinstance(answer, dict) or answer.get('object') not in OBJECTS or answer.get('issue') not in ISSUES:
            raise ValueError('unknown answer option')
        if not isinstance(answer.get('notes'), str) or len(answer['notes']) > 4000:
            raise ValueError('invalid notes')
        complete += answer['object'] != 'pending' and answer['issue'] != 'pending'
    return complete


def enumerate_candidates(rows, samples):
    lookups = {m: {(r['video_id'], r['frame']): r for r in rs} for m, rs in rows.items()}
    result = []
    for key in sorted(lookups[MODELS[0]]):
        base = lookups[MODELS[0]][key]
        paired = {m: {p['indice_anotacao']: p for p in lookups[m][key]['evaluation']['pares']} for m in MODELS}
        def add(stratum, model, index, box, target):
            result.append(dict(participant=samples[key]['group_id'], video=key[0], frame=key[1],
                               stratum=stratum, model=model, index=index, box=box, target=target))
        for i, annotation in enumerate(base['annotations']):
            label, *box = annotation
            if label not in (0, 2): continue
            if i not in paired[MODELS[0]]:
                add('fn_small' if label == 2 else 'fn_normal', MODELS[0], i, box, 'annotation')
                if label == 2 and any(i in paired[m] for m in MODELS[1:]):
                    add('small_recovered', MODELS[0], i, box, 'annotation')
            elif label == 0:
                add('tp_control', MODELS[0], i, box, 'annotation')
        base_boxes = {tuple(b) for b in base['boxes']}
        for m, stratum in zip(MODELS, ('fp_base', 'fp_hog', 'fp_compact')):
            row = lookups[m][key]
            for i in row['evaluation']['deteccoes_sem_par']:
                if row['labels'][i] not in (0, 2): continue
                if m != MODELS[0] and tuple(row['boxes'][i]) in base_boxes: continue
                add(stratum, m, i, row['boxes'][i], 'detection')
    return result, lookups


def render_card(image, case, rows):
    image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR) if image.ndim == 2 else image
    h, w = image.shape[:2];x, y, bw, bh = case['box']
    cw = min(w, max(192, int(bw+80)));ch = min(h, max(144, int(bh+60)))
    left = max(0, min(w-cw, int(x+bw/2-cw/2)));top = max(0, min(h-ch, int(y+bh/2-ch/2)))
    colors = {0: (0, 230, 255), 1: (235, 40, 190), 2: (255, 220, 0)}
    def panel(title, boxes=(), labels=(), target=True):
        crop = image[top:top+ch, left:left+cw].copy()
        for box, label in zip(boxes, labels):
            bx, by, ww, hh = box
            if bx+ww < left or bx > left+cw or by+hh < top or by > top+ch: continue
            start = (round(bx-left), round(by-top));end = (round(bx+ww-left), round(by+hh-top))
            cv2.rectangle(crop, start, end, colors[int(label)], 1)
            cv2.putText(crop, str(int(label)), start, cv2.FONT_HERSHEY_SIMPLEX, .3, colors[int(label)], 1)
        if target:
            cv2.rectangle(crop, (round(x-left)-3, round(y-top)-3), (round(x+bw-left)+3, round(y+bh-top)+3), (0, 130, 255), 1)
        # Preserve aspect ratio inside a fixed panel.
        scale = min(384/cw, 288/ch);resized = cv2.resize(crop, (round(cw*scale), round(ch*scale)), interpolation=cv2.INTER_NEAREST)
        canvas = np.full((324, 384, 3), 24, np.uint8)
        ox = (384-resized.shape[1])//2;oy = 36+(288-resized.shape[0])//2
        canvas[oy:oy+resized.shape[0], ox:ox+resized.shape[1]] = resized
        cv2.putText(canvas, title, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .52, (240, 240, 240), 1)
        return canvas
    annotations = rows[MODELS[0]]['annotations']
    panels = [panel('Original sem marcacoes', target=False),
              panel('Anotacoes | alvo laranja', [a[1:] for a in annotations], [a[0] for a in annotations])]
    for m, title in zip(MODELS, ('Base r5c01', 'RBF HOG r5c07', 'RBF compacto r5c02')):
        panels.append(panel(title, rows[m]['boxes'], rows[m]['labels']))
    legend = np.full((324, 384, 3), 24, np.uint8)
    for i, line in enumerate(('MESMO RECORTE NOS 5 PAINEIS', 'Laranja: alvo desta revisao', 'Amarelo: classe 0', 'Roxo: classe 1 (aglomerado)', 'Ciano: classe 2 (pequeno)', 'Cores nao indicam acerto/erro.', 'Use o quadro inteiro se precisar.')):
        cv2.putText(legend, line, (12, 35+i*34), cv2.FONT_HERSHEY_SIMPLEX, .49, (240, 240, 240), 1)
    panels.append(legend)
    return np.concatenate([np.concatenate(panels[:3], axis=1), np.concatenate(panels[3:], axis=1)]), [left, top, cw, ch]


def generate(batch):
    from scripts.limiarizacao.hibrido import read_manifest
    from scripts.hibridos.executar_rodada import MANIFEST
    from scripts.hibridos.ciclo_blobs_escalas import sample_data
    batch = Path(batch).resolve();output = batch/'revisao_erros'
    if output.exists(): raise FileExistsError('Review already exists; preserve previous answers')
    paths = {m: batch/f'predicoes_oof_{m}.json' for m in MODELS}
    rows = {m: read(p) for m, p in paths.items()}
    _, all_samples = read_manifest(MANIFEST)
    samples = {(s['video_id'], s['frame']): s for s in all_samples}
    validate_rows(rows, samples)
    if len(rows[MODELS[0]]) != 133: raise ValueError('unexpected training panel')
    candidates, lookups = enumerate_candidates(rows, samples)
    cases = select_cases(candidates)
    plan = read(batch/'plano.json')
    source_hashes = {};image_cache = {}
    for key in sorted(lookups[MODELS[0]]):
        sample = samples[key]
        for field in ('image', 'annotation'):
            path = sample[field];expected = plan['sources'].get(str(path))
            if expected is None or digest(path) != expected: raise ValueError('source changed: '+str(path))
            source_hashes[str(path)] = expected
        image, annotations = sample_data(sample)
        np.testing.assert_array_equal(annotations, np.asarray(lookups[MODELS[0]][key]['annotations']))
        image_cache[key] = image
    template = ROOT/'scripts/analise/templates/revisao_erros_blobs.html'
    code_paths = [Path(__file__), template, ROOT/'scripts/testes/test_revisao_erros_blobs.py',
                  ROOT/'scripts/limiarizacao/hibrido.py', ROOT/'scripts/hibridos/ciclo_blobs_escalas.py']
    code = {p.relative_to(ROOT).as_posix(): digest(p) for p in code_paths}
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    archive = ROOT/'scripts/historico/blobs/revisao_erros'/timestamp/'codigo.zip'
    archive.parent.mkdir(parents=True)
    with ZipFile(archive, 'x', ZIP_DEFLATED) as zipped:
        for name in code: zipped.write(ROOT/name, name)
    with ZipFile(archive) as zipped:
        for name, h in code.items(): assert hashlib.sha256(zipped.read(name)).hexdigest() == h
    inputs = {str(p.relative_to(ROOT)): digest(p) for p in paths.values()}
    dataset_id = hashlib.sha256(json.dumps({'inputs': inputs, 'cases': cases}, sort_keys=True).encode()).hexdigest()
    output.mkdir();(output/'imagens').mkdir()
    save(output/'plano.json', {'design': 'analise/plano_revisao_erros_blobs_round5.md',
         'design_sha256': digest(ROOT/'analise/plano_revisao_erros_blobs_round5.md'), 'seed': 42,
         'quotas_per_participant': {k: v[1] for k, v in STRATA.items()}, 'maximum_cases': 468,
         'inputs': inputs, 'sources': source_hashes, 'code': code,
         'archive': str(archive.relative_to(ROOT)), 'archive_sha256': digest(archive),
         'training_executed': False, 'inference_executed': False})
    for i, case in enumerate(cases, 1):
        key = (case['video'], case['frame']);frame_rows = {m: lookups[m][key] for m in MODELS}
        case['id'] = f'e{i:04d}';case['stratum_label'] = STRATA[case['stratum']][0]
        case['image'] = f'imagens/{case["id"]}.png'
        picture, crop = render_card(image_cache[key], case, frame_rows)
        ok, encoded = cv2.imencode('.png', picture)
        if not ok: raise ValueError('PNG encoding failed')
        target = output/case['image'];target.write_bytes(encoded.tobytes())
        np.testing.assert_array_equal(cv2.imdecode(np.frombuffer(target.read_bytes(), np.uint8), cv2.IMREAD_COLOR), picture)
        case['image_sha256'] = digest(target);case['crop'] = crop
        case['source_image'] = str(samples[key]['image']);case['source_annotation'] = str(samples[key]['annotation'])
        case['full_frames'] = {}
        for m in MODELS:
            full = batch/'imagens/oof'/m/f'{key[0]}_frame_{key[1]}'/'comparacao.png'
            if not full.is_file(): raise FileNotFoundError(full)
            case['full_frames'][m] = Path(os.path.relpath(full, output)).as_posix()
        case['pairing'] = {m: frame_rows[m]['evaluation']['por_grupo']['individuos'] for m in MODELS}
        if i % 50 == 0: print(f'REVIEW {i}/{len(cases)}', flush=True)
    counts = []
    for group in sorted({samples[k]['group_id'] for k in lookups[MODELS[0]]}):
        for stratum in STRATA:
            counts.append({'participant': group, 'stratum': stratum,
                           'available': sum(c['participant']==group and c['stratum']==stratum for c in candidates),
                           'selected': sum(c['participant']==group and c['stratum']==stratum for c in cases)})
    summary = {'status': 'pending_human_review', 'cases': len(cases), 'frames': len({(c['video'], c['frame']) for c in cases}),
               'participants': sorted({c['participant'] for c in cases}), 'strata': counts,
               'note': 'Diagnostic quotas with overlap suppression; not global prevalence estimates.',
               'verified_png_decode_exact': True, 'training_executed': False, 'inference_executed': False}
    payload = {'version': 1, 'dataset_id': dataset_id, 'cases': cases, 'summary': summary}
    save(output/'casos.json', payload);save(output/'resumo.json', summary)
    html = template.read_text(encoding='utf-8').replace('/*REVIEW_DATA*/null', json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c'))
    (output/'index.html').write_text(html, encoding='utf-8')
    for p, h in {**source_hashes, **{str(ROOT/p): h for p, h in inputs.items()}, **{str(ROOT/p): h for p, h in code.items()}}.items():
        assert digest(p) == h
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return output/'index.html'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('--validar-respostas', type=Path)
    args = parser.parse_args()
    if args.validar_respostas:
        print('Complete answers:', validate_answers(read(args.validar_respostas), read(args.batch/'revisao_erros/casos.json')))
    else: print(generate(args.batch))
