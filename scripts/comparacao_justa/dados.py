"""Read-only data layer: decoded frame caches, temporal aggregates and annotations.

Original videos and labels are only read. Decoded frames are cached as .npy
arrays (N, H, W, 3) BGR uint8 under resultados/cache/comparacao_justa/, with
the source video hash recorded next to them so a stale cache is refused.
"""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / 'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json'
CACHE = ROOT / 'resultados/cache/comparacao_justa'
# Same flow settings as the frozen aligned-median conditions of the temporal cycle (18/10/2026).
FLOW = {'pyr_scale': 0.5, 'levels': 3, 'winsize': 15, 'iterations': 3, 'poly_n': 5,
        'poly_sigma': 1.2, 'flags': 0, 'fb_threshold': 1.0, 'photo_threshold': 25.0}
NLM = {'h': 3.0, 'template_window': 7, 'search_window': 21}
TEMPORAL_KS = (3, 7)
INDIVIDUALS = (0, 2)


def digest(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


@lru_cache(maxsize=1)
def inventory() -> dict:
    data = json.loads(INVENTORY.read_text(encoding='utf-8'))
    return {video['participant']: video for video in data['videos']}


def participants() -> list:
    return sorted(inventory(), key=int)


def video_info(participant: str) -> dict:
    return inventory()[str(participant)]


def label_path(participant: str, frame: int) -> Path:
    video = Path(video_info(participant)['video_path'])
    return video.parent / 'labels' / f'{participant}_frame_{frame}.txt'


def ftid_path(participant: str) -> Path:
    video = Path(video_info(participant)['video_path'])
    return video.parent / 'labels_ftid'


def read_labels(path: Path) -> list:
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        label, x, y, w, h = map(float, line.split())
        if label not in (0, 1, 2) or not (0 < w <= 1 and 0 < h <= 1):
            raise ValueError(f'invalid annotation {path}:{number}')
        rows.append([int(label), x, y, w, h])
    return rows


def annotations(participant: str, frame: int) -> list:
    """Annotations as [class, x, y, w, h] in pixels (top-left origin), all classes."""
    info = video_info(participant)
    width, height = info['width'], info['height']
    return [[c, (x - w / 2) * width, (y - h / 2) * height, w * width, h * height]
            for c, x, y, w, h in read_labels(label_path(participant, frame))]


def annotated_frames(participant: str) -> list:
    count = video_info(participant)['frame_count']
    return [i for i in range(count) if label_path(participant, i).is_file()]


def sampled_frames(participant: str) -> list:
    """Stride-10 frames plus the last frame, as in the YOLO datasets (only frames with labels)."""
    count = video_info(participant)['frame_count']
    requested = sorted(set(range(0, count, 10)) | {count - 1})
    return [i for i in requested if label_path(participant, i).is_file()]


def _frames_file(participant: str, k: int) -> Path:
    name = 'k1' if k == 1 else f'aligned_median_k{k}'
    return CACHE / 'quadros' / name / f'{participant}.npy'


def _meta_file(participant: str, k: int) -> Path:
    return _frames_file(participant, k).with_suffix('.json')


def build_raw(participant: str) -> str:
    info = video_info(participant)
    target, meta = _frames_file(participant, 1), _meta_file(participant, 1)
    if meta.is_file() and target.is_file():
        return 'cached'
    if digest(info['video_path']) != info['video_sha256']:
        raise ValueError('video hash differs from inventory: ' + participant)
    target.parent.mkdir(parents=True, exist_ok=True)
    shape = (info['frame_count'], info['height'], info['width'], 3)
    temporary = target.with_suffix('.partial.npy')
    array = np.lib.format.open_memmap(temporary, mode='w+', dtype=np.uint8, shape=shape)
    capture, count = cv2.VideoCapture(str(info['video_path'])), 0
    try:
        while True:
            ok, image = capture.read()
            if not ok:
                break
            if count >= shape[0] or image.shape != shape[1:]:
                raise ValueError('decoded frames differ from inventory: ' + participant)
            array[count] = image
            count += 1
    finally:
        capture.release()
    if count != shape[0]:
        raise ValueError(f'decoded {count} frames, expected {shape[0]}: {participant}')
    array.flush()
    del array
    temporary.replace(target)
    meta.write_text(json.dumps({'participant': participant, 'video_sha256': info['video_sha256'],
                                'frames': count, 'kind': 'k1'}), encoding='utf-8')
    return 'built'


def frames(participant: str, k: int = 1) -> np.ndarray:
    path = _frames_file(participant, k)
    if not _meta_file(participant, k).is_file():
        raise FileNotFoundError('frame cache missing: ' + str(path))
    return np.load(path, mmap_mode='r')


def window_indices(target: int, count: int, k: int) -> list:
    from algoritmos.temporal.agregacao import window_indices as reference
    return list(reference(target, count, k))


def temporal_config(k: int) -> dict:
    return {'k': k, 'method': 'aligned_median', 'polarity': 'bright', 'flow': FLOW, 'nlm': NLM}


def _aggregate_range(participant: str, k: int, start: int, stop: int) -> int:
    from algoritmos.temporal.agregacao import aggregate
    raw = frames(participant, 1)
    output = np.load(_frames_file(participant, k).with_suffix('.partial.npy'), mmap_mode='r+')
    config = temporal_config(k)
    for target in range(start, stop):
        indices = window_indices(target, raw.shape[0], k)
        window = [np.ascontiguousarray(raw[i]) for i in indices]
        output[target], _ = aggregate(window, indices.index(target), config)
    output.flush()
    return stop - start


def build_aggregated(participant: str, k: int, workers: int) -> str:
    target, meta = _frames_file(participant, k), _meta_file(participant, k)
    if meta.is_file() and target.is_file():
        return 'cached'
    raw = frames(participant, 1)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix('.partial.npy')
    np.lib.format.open_memmap(temporary, mode='w+', dtype=np.uint8, shape=raw.shape).flush()
    step = 30
    chunks = [(start, min(start + step, raw.shape[0])) for start in range(0, raw.shape[0], step)]
    with ProcessPoolExecutor(workers) as pool:
        done = sum(pool.map(_aggregate_star, [(participant, k, a, b) for a, b in chunks]))
    if done != raw.shape[0]:
        raise RuntimeError('incomplete aggregation')
    temporary.replace(target)
    meta.write_text(json.dumps({'participant': participant, 'kind': f'aligned_median_k{k}',
                                'config': temporal_config(k), 'source': 'k1 cache',
                                'video_sha256': video_info(participant)['video_sha256']}), encoding='utf-8')
    return 'built'


def _aggregate_star(arguments):
    return _aggregate_range(*arguments)


def main():
    import argparse
    import os
    parser = argparse.ArgumentParser(description='Build frame caches for the fair comparison.')
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    parser.add_argument('--skip-temporal', action='store_true')
    args = parser.parse_args()
    for participant in participants():
        print(participant, 'k1', build_raw(participant), flush=True)
    if not args.skip_temporal:
        for k in TEMPORAL_KS:
            for participant in participants():
                print(participant, f'k{k}', build_aggregated(participant, k, args.workers), flush=True)


if __name__ == '__main__':
    main()
