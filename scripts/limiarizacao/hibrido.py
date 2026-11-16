"""Explicit image-manifest workflow for thresholding + SVM.

Run with python -m scripts.limiarizacao.hibrido. Nothing runs on import.
Training, comparison and inference are separate commands with new output folders.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
import csv

import cv2
import numpy as np

from algoritmos.classicos.limiarizacao import detectar
from algoritmos.classicos.limiarizacao_hibrida import (
    FEATURE_NAMES, SegmentationConfig, inspect_image, classify_candidates,
)
from algoritmos.classicos.svm_limiarizacao import label_candidates, train_model, save_model, load_model
from scripts.analise.avaliacao_deteccao import Objeto, avaliar as evaluate_classes
from scripts.analise.avaliacao_individuos import avaliar as evaluate_groups, agregar
from scripts.limiarizacao.inspecionar_imagem import (
    CAMPOS_DETECCAO, ler_anotacoes, ler_configuracao, objeto_sem_duplicatas, rejeitar_constante,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('algoritmos/classicos/limiarizacao_hibrida.py', 'algoritmos/classicos/svm_limiarizacao.py',
           'algoritmos/classicos/limiarizacao.py', 'algoritmos/classicos/classificacao.py',
           'algoritmos/classicos/comum.py', 'scripts/analise/avaliacao_deteccao.py',
           'scripts/analise/avaliacao_individuos.py', 'scripts/limiarizacao/hibrido.py',
           'scripts/limiarizacao/inspecionar_imagem.py')


def digest(content):
    return hashlib.sha256(content).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),
                      object_pairs_hook=objeto_sem_duplicatas, parse_constant=rejeitar_constante)


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def write_csv(path, rows, fields):
    with Path(path).open('x', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_manifest(path):
    path = Path(path).resolve()
    data = read_json(path)
    if set(data) != {'version', 'exposure_note', 'samples'} or data['version'] != 1:
        raise ValueError('manifest requires version=1, exposure_note and samples')
    if not isinstance(data['exposure_note'], str) or not data['exposure_note'].strip():
        raise ValueError('describe previous exposure to these data in exposure_note')
    if not isinstance(data['samples'], list) or not data['samples']:
        raise ValueError('samples must be a nonempty list')
    groups, videos, seen_frames, seen_paths = {}, {}, set(), set()
    samples = []
    for item in data['samples']:
        if set(item) != {'image', 'annotation', 'video_id', 'group_id', 'frame', 'split'}:
            raise ValueError('invalid sample fields')
        if any(not isinstance(item[k], str) or not item[k].strip() for k in ('image', 'annotation', 'video_id', 'group_id')):
            raise ValueError('paths, video_id and group_id must be nonempty strings')
        if item['split'] not in ('train', 'validation', 'test') or type(item['frame']) is not int or item['frame'] < 0:
            raise ValueError('invalid split or frame')
        group, video, split = item['group_id'], item['video_id'], item['split']
        if groups.setdefault(group, split) != split or videos.setdefault(video, (group, split)) != (group, split):
            raise ValueError('group/video leakage across partitions or inconsistent group identity')
        frame = (video, item['frame'])
        image = (path.parent / item['image']).resolve()
        annotation = (path.parent / item['annotation']).resolve()
        if frame in seen_frames or image in seen_paths:
            raise ValueError('duplicate image or video/frame')
        seen_frames.add(frame)
        seen_paths.add(image)
        samples.append({**item, 'image': image, 'annotation': annotation})
    return data, samples


def load_sample(item):
    image_bytes = item['image'].read_bytes()
    annotation_bytes = item['annotation'].read_bytes()
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError(f'cannot decode {item["image"]}')
    height, width = image.shape[:2]
    annotations = []
    for row in ler_anotacoes(annotation_bytes):
        w, h = row['caixa_largura_norm'] * width, row['caixa_altura_norm'] * height
        x, y = row['caixa_centro_x_norm'] * width - w/2, row['caixa_centro_y_norm'] * height - h/2
        annotations.append(Objeto(row['indice_anotacao'], row['classe'], x, y, w, h))
    provenance = {**{k: str(v) if isinstance(v, Path) else v for k, v in item.items()},
                  'image_sha256': digest(image_bytes), 'annotation_sha256': digest(annotation_bytes),
                  'pixels_sha256': digest(str((image.shape, str(image.dtype))).encode() + image.tobytes())}
    return image, annotations, provenance


def write_inspection(directory, inspection, result, *, existing=False):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=existing)
    for name, mask in {**{f'mask_{k}': v for k, v in inspection.masks.items()},
                       'processed': inspection.processed}.items():
        success, encoded = cv2.imencode('.png', mask)
        if not success:
            raise ValueError('PNG encoding failed')
        (directory / f'{name}.png').write_bytes(encoded.tobytes())
    rows = []
    for candidate in inspection.candidates:
        box = candidate.detection.caixa
        rows.append({'component_id': candidate.component_id, 'reason': candidate.reason,
                     'x': box.x, 'y': box.y, 'width': box.largura, 'height': box.altura,
                     **dict(zip(FEATURE_NAMES, candidate.features))})
    write_csv(directory/'candidates.csv', rows,
              ['component_id', 'reason', 'x', 'y', 'width', 'height', *FEATURE_NAMES])
    write_csv(directory/'deteccoes.csv', result.registros(), CAMPOS_DETECCAO)
    (directory/'predicoes.txt').write_text('\n'.join(result.linhas_yolo()) + '\n', encoding='utf-8')
    write_json(directory/'diagnostics.json', {
        'configuration': asdict(inspection.config), 'fingerprint': inspection.config.fingerprint,
        'threshold': inspection.threshold, 'components': len(inspection.candidates),
        'accepted': len(inspection.accepted), 'counts': dict(Counter(c.reason for c in inspection.candidates)),
    })


def extraction(args, config):
    manifest, samples = read_manifest(args.manifest)
    selected = [s for s in samples if s['split'] == 'train']
    if not selected:
        raise ValueError('no training samples')
    xs, ys, groups, assignments, sources = [], [], [], [], []
    pixel_groups = {}
    for number, sample in enumerate(selected):
        image, annotations, source = load_sample(sample)
        previous = pixel_groups.setdefault(source['pixels_sha256'], sample['group_id'])
        if previous != sample['group_id']:
            raise ValueError('identical decoded image occurs in distinct training groups')
        inspection = inspect_image(image, config)
        rows = label_candidates(inspection, annotations)
        features = inspection.features
        for row in rows:
            assignments.append({'sample_index': number, **row})
            xs.append(features[row['candidate_index']])
            ys.append(row['label'] if row['status'] == 'matched' else -1)
            groups.append(sample['group_id'])
        sources.append(source)
        write_json(args.out / f'labels_{number:06d}.json', {
            'source': source, 'assignments': rows,
            'annotation_count': len(annotations), 'accepted_count': len(inspection.accepted),
            'discarded_count': len(inspection.candidates) - len(inspection.accepted),
        })
    np.savez_compressed(args.out/'features.npz',
                        features=np.asarray(xs, dtype=float).reshape(-1, len(FEATURE_NAMES)),
                        labels=np.asarray(ys, dtype=np.int64), groups=np.asarray(groups, dtype=str))
    coverage = {}
    for group in sorted({s['group_id'] for s in selected}):
        coverage[group] = {str(label): sum(g == group and y == label for g, y in zip(groups, ys))
                           for label in (0, 1, 2)}
    report = {'version': 1, 'feature_names': list(FEATURE_NAMES), 'fingerprint': config.fingerprint,
              'sources': sources, 'exposure_note': manifest['exposure_note'],
              'assignment_counts': dict(Counter(r['status'] for r in assignments)),
              'assignments': assignments, 'matched_by_group_class': coverage,
              'manifest_sha256': digest(args.manifest.read_bytes()), 'configuration': asdict(config),
              'code_sha256': {p: digest((ROOT/p).read_bytes()) for p in SOURCES},
              'versions': {'numpy': np.__version__, 'opencv': cv2.__version__},
              'features_sha256': digest((args.out/'features.npz').read_bytes())}
    write_json(args.out/'cache.json', report)


def read_cache(directory, manifest_path, config):
    _, samples = read_manifest(manifest_path)
    selected = [s for s in samples if s['split'] == 'train']
    report = read_json(directory/'cache.json')
    expected = {'version': 1, 'feature_names': list(FEATURE_NAMES), 'fingerprint': config.fingerprint,
                'manifest_sha256': digest(manifest_path.read_bytes()),
                'code_sha256': {p: digest((ROOT/p).read_bytes()) for p in SOURCES},
                'versions': {'numpy': np.__version__, 'opencv': cv2.__version__},
                'features_sha256': digest((directory/'features.npz').read_bytes())}
    if any(report.get(key) != value for key, value in expected.items()):
        raise ValueError('stale or incompatible feature cache')
    if len(selected) != len(report['sources']) or not selected:
        raise ValueError('cache training sources do not match manifest')
    for sample, source in zip(selected, report['sources']):
        if any(source.get(k) != (str(v) if isinstance(v, Path) else v) for k, v in sample.items()):
            raise ValueError('cache source identity mismatch')
        for key in ('image', 'annotation'):
            if digest(sample[key].read_bytes()) != source[key + '_sha256']:
                raise ValueError('source changed since feature extraction')
    with np.load(directory/'features.npz', allow_pickle=False) as data:
        xs, ys, groups = data['features'], data['labels'], data['groups']
    if (xs.shape != (len(ys), len(FEATURE_NAMES)) or ys.ndim != 1 or groups.shape != ys.shape
            or not np.isfinite(xs).all() or not np.isin(ys, [-1, 0, 1, 2]).all()
            or not set(groups.tolist()).issubset({s['group_id'] for s in selected})):
        raise ValueError('invalid cached feature arrays')
    matched = ys >= 0
    return xs[matched], ys[matched], groups[matched], report


def training(args, config):
    if args.cache is None:
        extraction(args, config)
    directory = args.cache if args.cache is not None else args.out
    xs, ys, groups, cache_report = read_cache(directory, args.manifest, config)
    model, report = train_model(xs, ys, groups,
                                config.fingerprint, args.c, args.gamma, args.folds, args.seed)
    # Include even training groups that produced no usable training pairs.
    model.train_groups = tuple(sorted({s['group_id'] for s in cache_report['sources']}))
    report.update({key: cache_report[key] for key in (
        'sources', 'exposure_note', 'assignment_counts', 'manifest_sha256', 'configuration',
        'matched_by_group_class')})
    report['cache_metadata_sha256'] = digest((directory/'cache.json').read_bytes())
    save_model(model, report, args.out / 'model')
    write_json(args.out/'report.json', report)


def aggregate_classes(evaluations):
    counts = {str(k): {'tp': 0, 'fp': 0, 'fn': 0} for k in (0, 1, 2)}
    for evaluation in evaluations:
        for key, values in evaluation['principal']['por_classe'].items():
            for field in ('tp', 'fp', 'fn'):
                counts[key][field] += values[field]
    for values in counts.values():
        tp, fp, fn = (values[k] for k in ('tp', 'fp', 'fn'))
        values.update(precisao=tp/(tp+fp) if tp+fp else None,
                      recall=tp/(tp+fn) if tp+fn else None,
                      f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)
    return counts


def comparison(args, config):
    manifest, samples = read_manifest(args.manifest)
    selected = [s for s in samples if s['split'] == args.split]
    if not selected:
        raise ValueError('no samples in requested comparison split')
    model = load_model(args.model)
    metadata = read_json(args.model/'metadata.json')
    training_sources = metadata['training']['sources']
    seen_videos = {s['video_id'] for s in training_sources}
    seen_pixels = {s['pixels_sha256'] for s in training_sources}
    if any(s['group_id'] in model.train_groups or s['video_id'] in seen_videos for s in selected):
        raise ValueError('comparison contains training groups/videos')
    base = SegmentationConfig.from_dict({'base': ler_configuracao(args.baseline.read_bytes())}).base
    if model.fingerprint != config.fingerprint:
        raise ValueError('model does not match segmentation configuration')
    branch_frames = {k: [] for k in ('baseline', 'enhanced_area', 'enhanced_svm')}
    sources = []
    for number, sample in enumerate(selected):
        image, annotations, source = load_sample(sample)
        if source['pixels_sha256'] in seen_pixels:
            raise ValueError('comparison image duplicates training pixels')
        started = perf_counter()
        baseline_result = detectar(image, base)
        baseline_time = perf_counter() - started
        started = perf_counter()
        inspection = inspect_image(image, config)
        segmentation_time = perf_counter() - started
        started = perf_counter()
        area_result = classify_candidates(inspection)
        area_time = perf_counter() - started
        started = perf_counter()
        svm_result = classify_candidates(inspection, model)
        svm_time = perf_counter() - started
        for name, result, seconds in (
            ('baseline', baseline_result, baseline_time),
            ('enhanced_area', area_result, segmentation_time + area_time),
            ('enhanced_svm', svm_result, segmentation_time + svm_time),
        ):
            objects = [Objeto(i, int(d.classe), d.caixa.x, d.caixa.y, d.caixa.largura, d.caixa.altura)
                       for i, d in enumerate(result.deteccoes)]
            record = {'sample_index': number, 'video_id': sample['video_id'], 'frame': sample['frame'],
                      'seconds': seconds, 'groups': evaluate_groups(annotations, objects),
                      'classes': evaluate_classes(annotations, objects)}
            branch_frames[name].append(record)
            directory = args.out / name / f'frame_{number:06d}'
            directory.mkdir(parents=True, exist_ok=False)
            write_csv(directory/'deteccoes.csv', result.registros(), CAMPOS_DETECCAO)
            write_json(directory/'evaluation.json', record)
        write_inspection(args.out/'diagnostics'/f'frame_{number:06d}', inspection, svm_result)
        sources.append(source)
    report = {'split': args.split, 'exposure_note': manifest['exposure_note'],
              'sources': sources, 'configuration': asdict(config), 'baseline': asdict(base),
              'model_metadata_sha256': digest((args.model/'metadata.json').read_bytes()),
              'timing_note': 'Wall time, no I/O; enhanced branches share the same segmentation cost. Not a controlled benchmark.',
              'branches': {}}
    def summary(rows):
        return {'frames': len(rows), 'seconds': sum(r['seconds'] for r in rows),
                'groups': agregar([r['groups'] for r in rows]),
                'per_class': aggregate_classes([r['classes'] for r in rows])}
    for name, rows in branch_frames.items():
        by_video = defaultdict(list)
        for row in rows:
            by_video[row['video_id']].append(row)
        report['branches'][name] = {**summary(rows), 'by_video': {v: summary(rs) for v, rs in by_video.items()}}
    write_json(args.out/'report.json', report)


def inference(args, config):
    content = args.image.read_bytes()
    image = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError('cannot decode image')
    model = load_model(args.model) if args.model else None
    inspection = inspect_image(image, config)
    result = classify_candidates(inspection, model)
    # This command just created the folder and its execution record.
    write_inspection(args.out, inspection, result, existing=True)
    write_json(args.out/'source.json', {'image': str(args.image.resolve()), 'sha256': digest(content),
               'model_metadata_sha256': digest((args.model/'metadata.json').read_bytes()) if args.model else None})


def main(argv=None):
    parser = argparse.ArgumentParser(description='Limiarização aprimorada e SVM; execução explícita, sem sobrescrever saídas.')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('extract', 'train', 'compare', 'inspect'):
        command = commands.add_parser(name)
        command.add_argument('--config', type=Path, required=True)
        command.add_argument('--out', type=Path, required=True, help='Pasta nova para esta execução.')
        if name != 'inspect':
            command.add_argument('--manifest', type=Path, required=True)
        if name == 'train':
            command.add_argument('--cache', type=Path, help='Cache previamente produzido por extract.')
            command.add_argument('--c', type=float, nargs='+', required=True)
            command.add_argument('--gamma', type=float, nargs='+', required=True)
            command.add_argument('--folds', type=int, required=True)
            command.add_argument('--seed', type=int, required=True)
        elif name in ('compare', 'inspect'):
            command.add_argument('--model', type=Path, required=name == 'compare', help='Modelo joblib local confiável.')
        if name == 'compare':
            command.add_argument('--baseline', type=Path, required=True)
            command.add_argument('--split', choices=('validation', 'test'), required=True)
        if name == 'inspect':
            command.add_argument('--image', type=Path, required=True)
    args = parser.parse_args(argv)
    record = None
    try:
        config = SegmentationConfig.from_dict(read_json(args.config))
        args.out = args.out.resolve()
        if any(part.lower() in ('bases_de_dados', 'secrets', 'target', 'node_modules', '.git') for part in args.out.parts):
            raise ValueError('output cannot be inside preserved data or protected directories')
        args.out.mkdir(parents=True, exist_ok=False)
        import sklearn
        import scipy
        record = {'status': 'running', 'command': args.command,
                  'started_utc': datetime.now(timezone.utc).isoformat(),
                  'arguments': {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
                  'config_sha256': digest(args.config.read_bytes()),
                  'code_sha256': {p: digest((ROOT/p).read_bytes()) for p in SOURCES},
                  'versions': {'python': platform.python_version(), 'numpy': np.__version__,
                               'opencv': cv2.__version__, 'sklearn': sklearn.__version__, 'scipy': scipy.__version__}}
        write_json(args.out/'execution.json', record)
        {'extract': extraction, 'train': training, 'compare': comparison, 'inspect': inference}[args.command](args, config)
        record.update(status='completed', ended_utc=datetime.now(timezone.utc).isoformat())
        record['output_sha256'] = {p.relative_to(args.out).as_posix(): digest(p.read_bytes())
                                  for p in args.out.rglob('*') if p.is_file() and p != args.out/'execution.json'}
        write_json(args.out/'execution.json', record)
        print(f'Concluído: {args.out}')
        return 0
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, ImportError) as error:
        if record is not None:
            record.update(status='failed', error=f'{type(error).__name__}: {error}')
            write_json(args.out/'execution.json', record)
        print(f'Erro: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
