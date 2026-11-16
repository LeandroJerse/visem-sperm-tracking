"""Read-only inventory from the approved existing manifests, with provenance."""
import json
import math
from pathlib import Path

from .frames import file_digest, probe_video

digest = file_digest
PARTITIONS = {'train': {'11','15','19','21','22','23','35','36','60'},
              'validation': {'12','30','47'}, 'selection': {'13','29','52','54'},
              'final': {'14','24','38','82'}}


def read_annotations(path: Path) -> list:
    objects = []
    for line_number, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            label, x, y, w, h = map(float, line.split())
            if (label not in (0, 1, 2) or not all(math.isfinite(v) for v in (x,y,w,h))
                    or not 0 < w <= 1 or not 0 < h <= 1
                    or x-w/2 < -1e-6 or y-h/2 < -1e-6
                    or x+w/2 > 1+1e-6 or y+h/2 > 1+1e-6):
                raise ValueError('invalid class or normalized box')
        except ValueError as error:
            raise ValueError(f'invalid annotation {path}:{line_number}') from error
        objects.append([int(label), x, y, w, h])
    return objects


def validate_inventory(manifest: dict) -> None:
    if not manifest.get('samples'):
        raise ValueError('empty inventory')
    ids, frames, groups, hashes = set(), set(), {}, {}
    def verify(path, expected):
        path = str(Path(path).resolve())
        if path not in hashes:
            hashes[path] = digest(Path(path))
        if hashes[path] != expected:
            raise ValueError(f'file hash mismatch: {path}')
    for source in manifest.get('sources', []):
        verify(source['path'], source['sha256'])
    video_paths = set()
    for video in manifest.get('videos', []):
        path = str(Path(video['video_path']).resolve())
        if path in video_paths:
            raise ValueError('duplicate video record')
        video_paths.add(path)
        participant, split = video['participant'], video['split']
        if split not in PARTITIONS or participant not in PARTITIONS[split]:
            raise ValueError('video outside approved partition')
        groups[participant] = split
        verify(path, video['video_sha256'])
        if any(video.get(key) != value for key,value in probe_video(Path(path)).items()):
            raise ValueError('video metadata mismatch')
        if 'annotations' in video:
            if [a['frame_index'] for a in video['annotations']] != list(range(video['frame_count'])):
                raise ValueError('missing or duplicate video annotations')
            for annotation in video['annotations']:
                verify(annotation['path'], annotation['sha256'])
                read_annotations(Path(annotation['path']))
    for sample in manifest['samples']:
        identity = sample['id']
        participant, split = sample['participant'], sample['split']
        if split not in PARTITIONS or participant not in PARTITIONS[split]:
            raise ValueError('participant outside approved partition')
        if participant in groups and groups[participant] != split:
            raise ValueError('participant crosses partitions')
        groups[participant] = split
        index = sample['frame_index']
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < sample['frame_count']:
            raise ValueError('invalid frame index')
        frame_key = (str(Path(sample['video_path']).resolve()), index)
        if identity in ids or frame_key in frames:
            raise ValueError('duplicate sample or video frame')
        ids.add(identity); frames.add(frame_key)
        for kind in ('video', 'annotation', 'image'):
            if kind == 'image' and 'image_path' not in sample:
                continue
            path = str(Path(sample[f'{kind}_path']).resolve())
            if path not in hashes:
                hashes[path] = digest(Path(path))
            if hashes[path] != sample[f'{kind}_sha256']:
                raise ValueError(f'{kind} hash mismatch: {path}')
        read_annotations(Path(sample['annotation_path']))
    if manifest.get('profile') == 'temporal_20261018':
        for split, expected in [('train',133),('validation',45),('selection',60)]:
            rows = [s for s in manifest['samples'] if s['split']==split]
            if len(rows) != expected or {s['participant'] for s in rows} != PARTITIONS[split]:
                raise ValueError(f'approved participant/sample coverage mismatch: {split}')
        for split, expected in [('selection',5850),('final',5910)]:
            rows = [v for v in manifest.get('videos',[]) if v['split']==split]
            if ({v['participant'] for v in rows} != PARTITIONS[split]
                    or sum(v['frame_count'] for v in rows) != expected
                    or any('annotations' not in v for v in rows)):
                raise ValueError(f'approved video coverage mismatch: {split}')


def build_inventory(root: Path) -> dict:
    root = Path(root).resolve()
    sources = []
    def load(relative):
        path = root / relative
        sources.append(dict(path=str(path), sha256=digest(path)))
        return json.loads(path.read_text(encoding='utf-8'))
    original = load('scripts/limiarizacao/svm/manifest.json')
    sample_rows = []
    for row in original['samples']:
        base = root / 'scripts/limiarizacao/svm'
        image, annotation = (base/row['image']).resolve(), (base/row['annotation']).resolve()
        sample_rows.append(dict(participant=str(row['group_id']), video_id=str(row['video_id']),
                                frame_index=row['frame'], split=row['split'],
                                image_path=str(image), annotation_path=str(annotation)))
    selection = load('scripts/watershed/selecao/plano.json')
    for row in selection['quadros']:
        sample_rows.append(dict(participant=str(row['video_id']), video_id=str(row['video_id']),
                                frame_index=row['quadro'], split='selection',
                                image_path=str(root/row['imagem']), annotation_path=str(root/row['anotacao']),
                                image_sha256=row['imagem_sha256'], annotation_sha256=row['anotacao_sha256']))
    videos = {}
    for split, filename in [('selection','plano_selecao.json'), ('final','plano_final.json')]:
        plan = load(f'scripts/watershed/videos/{filename}')
        for row in plan['videos']:
            path = root/row['arquivo']
            metadata = probe_video(path)
            expected = dict(width=row['largura'],height=row['altura'],fps=row['fps'],frame_count=row['quantidade_quadros'])
            if metadata != expected or digest(path) != row['sha256']:
                raise ValueError(f'historical video metadata/hash mismatch: {path}')
            annotations = []
            for annotation in row['anotacoes']:
                annotations.append(dict(frame_index=annotation['quadro'], path=str(root/annotation['arquivo']), sha256=annotation['sha256']))
            videos[str(row['video_id'])] = dict(participant=str(row['video_id']), split=split,
                video_path=str(path), video_sha256=row['sha256'], annotations=annotations, **metadata)
    samples = []
    for row in sample_rows:
        video_id = row.pop('video_id')
        if video_id != row['participant']:
            raise ValueError('participant/video mapping needs explicit review')
        if video_id not in videos:
            path = root/f'bases_de_dados/visem_tracking/dataset/Train/{video_id}/{video_id}.mp4'
            videos[video_id] = dict(participant=video_id, split=row['split'], video_path=str(path),
                                    video_sha256=digest(path), **probe_video(path))
        video = {key:value for key,value in videos[video_id].items() if key not in ('annotations',)}
        sample = {**video, **row, 'id': f'{video_id}:{row["frame_index"]}',
                  'exposure_history': original['exposure_note']}
        for kind in ('image','annotation'):
            sample.setdefault(f'{kind}_sha256', digest(Path(sample[f'{kind}_path'])))
        samples.append(sample)
    manifest = dict(schema_version=1, profile='temporal_20261018', sources=sources, samples=samples, videos=list(videos.values()))
    validate_inventory(manifest)
    for split, expected in [('train',133),('validation',45),('selection',60)]:
        if sum(row['split']==split for row in samples) != expected:
            raise ValueError(f'inventory differs from approved count: {split}')
    for split, expected in [('selection',5850),('final',5910)]:
        rows = [v for v in videos.values() if v['split']==split]
        if {v['participant'] for v in rows} != PARTITIONS[split] or sum(v['frame_count'] for v in rows) != expected:
            raise ValueError(f'video inventory differs: {split}')
        for video in rows:
            if [a['frame_index'] for a in video['annotations']] != list(range(video['frame_count'])):
                raise ValueError('missing or duplicate video annotations')
            for annotation in video['annotations']:
                path = Path(annotation['path'])
                if digest(path) != annotation['sha256']:
                    raise ValueError(f'annotation hash mismatch: {path}')
                read_annotations(path)
    return manifest
