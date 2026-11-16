"""Verified sequential decoding with a single bounded nine-frame cache."""
from collections import OrderedDict
from pathlib import Path
import hashlib
import math
import threading

import cv2

from algoritmos.temporal.agregacao import window_indices

DECODER_ID = hashlib.sha256(cv2.getBuildInformation().encode()).hexdigest()
_lock = threading.RLock()
_state = {}


def file_digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def probe_video(path: Path) -> dict:
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise ValueError(f'cannot open video: {path}')
        result = dict(width=int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
                      height=int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                      fps=float(capture.get(cv2.CAP_PROP_FPS)),
                      frame_count=int(capture.get(cv2.CAP_PROP_FRAME_COUNT)))
        if any(not math.isfinite(v) or v <= 0 for v in result.values()):
            raise ValueError('invalid video metadata')
        return result
    finally:
        capture.release()


def clear_cache():
    with _lock:
        if 'capture' in _state:
            _state['capture'].release()
        _state.clear()


def decode_frame(capture):
    """Narrow decoding boundary for testing truncation without a real dataset."""
    return capture.read()


def read_window(sample: dict, k: int):
    """Return copied frames, target offset and exact zero-based source indices.

    Always verify content hash, including cache hits. No codec seek is used.
    A backward request outside the nine-frame cache restarts from frame zero.
    """
    with _lock:
        path = Path(sample['video_path']).resolve()
        actual_hash = file_digest(path)
        if actual_hash != sample['video_sha256']:
            clear_cache()
            raise ValueError('video hash mismatch')
        metadata = probe_video(path)
        for field, value in metadata.items():
            if field not in sample or not math.isclose(value, sample[field], rel_tol=1e-8, abs_tol=1e-8):
                raise ValueError(f'video metadata mismatch: {field}')
        indices = window_indices(sample['frame_index'], metadata['frame_count'], k)
        key = (str(path), actual_hash, cv2.__version__, DECODER_ID)
        if (_state.get('key') != key or
                (indices[0] < _state.get('next_index', 0) and indices[0] not in _state.get('frames', {}))):
            clear_cache()
            capture = cv2.VideoCapture(str(path))
            if not capture.isOpened():
                capture.release()
                raise ValueError('cannot open video decoder')
            _state.update(key=key, capture=capture, frames=OrderedDict(), next_index=0)
        try:
            while _state['next_index'] <= indices[-1]:
                index = _state['next_index']
                ok, frame = decode_frame(_state['capture'])
                if not ok or frame is None:
                    raise ValueError(f'decode failed at frame {index}: {path}')
                if frame.shape != (metadata['height'], metadata['width'], 3):
                    raise ValueError(f'decoded geometry mismatch at frame {index}')
                _state['frames'][index] = frame
                _state['next_index'] += 1
                while len(_state['frames']) > 9:
                    _state['frames'].popitem(last=False)
            frames = [_state['frames'][index].copy() for index in indices]
        except Exception:
            clear_cache()
            raise
        return frames, indices.index(sample['frame_index']), indices
