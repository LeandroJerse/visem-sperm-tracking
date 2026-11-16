"""Read-only annotation census; no detector, model, image decoding or split selection."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DEVELOPMENT = {'11', '12', '15', '19', '21', '22', '23', '30', '35', '36', '47', '60'}
SELECTION = {'13', '29', '52', '54'}
FINAL = {'14', '24', '38', '82'}


def census():
    dataset = ROOT/'bases_de_dados/visem_tracking/dataset/Train'
    metadata = ROOT/'bases_de_dados/visem_tracking/metadata'
    reference_path = metadata/'sperm_counts_per_frame.csv'
    with reference_path.open(encoding='utf-8-sig', newline='') as handle:
        reference = {row['frame_name']: tuple(int(row[k]) for k in
                     ('sperm_count', 'cluster_count', 'small_or_pinhead_count'))
                     for row in csv.DictReader(handle, skipinitialspace=True)}
    videos, issues, frames = [], [], []
    all_digest = hashlib.sha256()
    matched_reference = set()
    for directory in sorted(dataset.iterdir(), key=lambda p: int(p.name) if p.name.isdigit() else -1):
        if not directory.is_dir():
            continue
        video = directory.name
        images = {p.stem for p in (directory/'images').glob('*.jpg')}
        labels = sorted((directory/'labels').glob('*.txt'))
        stems = {p.stem for p in labels}
        counts, present = Counter(), Counter()
        empty = 0
        valid_rows = 0
        for path in labels:
            content = path.read_bytes()
            relative = path.relative_to(ROOT).as_posix()
            all_digest.update((relative + '\0' + hashlib.sha256(content).hexdigest() + '\n').encode())
            match = re.fullmatch(re.escape(video) + r'_frame_(\d+)', path.stem)
            if not match:
                issues.append({'path': relative, 'reason': 'unexpected_frame_name'})
                continue
            frame = int(match[1])
            counter = Counter()
            for line_number, line in enumerate(content.decode('utf-8-sig').splitlines(), 1):
                if not line.strip():
                    continue
                fields = line.split()
                try:
                    if len(fields) != 5 or fields[0] not in ('0', '1', '2'):
                        raise ValueError('expected five fields and class 0/1/2')
                    cx, cy, w, h = map(float, fields[1:])
                    if not all(math.isfinite(x) for x in (cx, cy, w, h)):
                        raise ValueError('nonfinite coordinates')
                    if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < w <= 1 and 0 < h <= 1):
                        raise ValueError('invalid normalized coordinates')
                    if min(cx-w/2, cy-h/2) < -1e-8 or max(cx+w/2, cy+h/2) > 1+1e-8:
                        raise ValueError('box outside image')
                    counter[int(fields[0])] += 1
                    valid_rows += 1
                except ValueError as error:
                    issues.append({'path': relative, 'line': line_number, 'reason': str(error)})
            actual = tuple(counter[k] for k in range(3))
            if path.stem not in reference:
                issues.append({'path': relative, 'reason': 'absent_from_count_metadata'})
            else:
                matched_reference.add(path.stem)
                if actual != reference[path.stem]:
                    issues.append({'path': relative, 'reason': 'count_metadata_mismatch',
                                   'actual': actual, 'metadata': reference[path.stem]})
            empty += int(not sum(actual))
            counts.update(counter)
            present.update(k for k in range(3) if counter[k])
            frames.append({'video_id': video, 'frame': frame, 'counts': actual,
                           'image_present': path.stem in images})
        usage = ('development' if video in DEVELOPMENT else 'selection' if video in SELECTION
                 else 'final' if video in FINAL else 'unmapped')
        videos.append({'video_id': video, 'historical_usage': usage, 'jpeg_files': len(images),
                       'annotation_files': len(labels), 'empty_annotation_files': empty,
                       'valid_annotation_rows': valid_rows,
                       'class_counts': [counts[k] for k in range(3)],
                       'frames_with_class': [present[k] for k in range(3)],
                       'images_without_labels': sorted(images-stems),
                       'labels_without_images': sorted(stems-images),
                       'tracking_label_files': len(list((directory/'labels_ftid').glob('*.txt'))),
                       'mp4_files': [p.name for p in directory.glob('*.mp4')]})
    participant_path = metadata/'participant_related_data_Train.csv'
    with participant_path.open(encoding='utf-8-sig', newline='') as handle:
        participant_ids = [row['ID'].strip() for row in csv.DictReader(handle)]
    with (ROOT/'bases_de_dados/visem/metadata/videos.csv').open(encoding='utf-8-sig', newline='') as handle:
        catalog = list(csv.DictReader(handle, delimiter=';'))
    totals = {key: sum(v[key] for v in videos) for key in
              ('jpeg_files', 'annotation_files', 'empty_annotation_files', 'valid_annotation_rows', 'tracking_label_files')}
    totals['class_counts'] = [sum(v['class_counts'][k] for v in videos) for k in range(3)]
    totals['videos_with_class'] = [sum(v['class_counts'][k] > 0 for v in videos) for k in range(3)]
    return {'version': 1, 'date': '2026-10-03', 'class_order': ['normal', 'aglomerado', 'pequeno'],
            'scope': 'All local VISEM-Tracking labels; no image/video decoding or tracking-ID census.',
            'annotation_content_digest': all_digest.hexdigest(),
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'count_metadata_sha256': hashlib.sha256(reference_path.read_bytes()).hexdigest(),
            'video_count': len(videos), 'totals': totals, 'videos': videos, 'frames': frames,
            'issues': issues, 'unmatched_count_metadata_rows': sorted(set(reference)-matched_reference),
            'metadata_id_audit': {'participant_rows': len(participant_ids),
                                  'unique_ids': len(set(participant_ids)),
                                  'video_ids_missing_in_participant_table': sorted({v['video_id'] for v in videos}-set(participant_ids)),
                                  'interpretation': 'ID agrees across tables; no explicit separate donor-to-video relationship verified. Clinical values not exported.'},
            'visem_catalog_rows': len(catalog),
            'visem_avi_files': len(list((ROOT/'bases_de_dados/visem/videos').glob('*.avi')))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    if not args.out.resolve().is_relative_to((ROOT/'analise').resolve()):
        raise ValueError('Output must be under analise/, never inside source data.')
    result = census()
    with args.out.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k not in ('frames', 'videos', 'issues')}, ensure_ascii=False))
    print('issues:', len(result['issues']))
    for video in result['videos']:
        print(video['video_id'], video['historical_usage'], video['annotation_files'], video['class_counts'])
