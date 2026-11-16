"""Pure temporal aggregation in the target frame's geometry.

Inputs are consecutive, unique video frames supplied by the caller. This module
does not decode videos, read annotations or select detector configurations.
"""
from copy import deepcopy
from numbers import Integral, Real

import cv2
import numpy as np

K_VALUES = (1, 3, 4, 5, 7, 9)
METHODS = ('mean', 'median', 'extreme', 'aligned_mean', 'aligned_median', 'nlm')
FLOW_DEFAULTS = dict(pyr_scale=.5, levels=3, winsize=15, iterations=3,
                     poly_n=5, poly_sigma=1.2, flags=0,
                     fb_threshold=1., photo_threshold=25.)
NLM_DEFAULTS = dict(h=3., template_window=7, search_window=21)


def _integer(value, name, minimum=0):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')
    return int(value)


def _real(value, name, minimum=0):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real) or not np.isfinite(value) or value < minimum:
        raise ValueError(f'{name} must be finite and >= {minimum}')
    return float(value)


def validate_config(config: dict) -> dict:
    """Return an independent configuration with explicit effective parameters."""
    if not isinstance(config, dict):
        raise ValueError('config must be a dictionary')
    result = deepcopy(config)
    k = _integer(result.get('k'), 'k', 1)
    if k not in K_VALUES or result.get('method') not in METHODS:
        raise ValueError('unsupported k or method')
    if result.get('polarity', 'bright') not in ('bright', 'dark'):
        raise ValueError('unsupported polarity')
    result['polarity'] = result.get('polarity', 'bright')
    if result['method'] == 'nlm' and k != 1 and k % 2 == 0:
        raise ValueError('NLM requires an odd temporal window')
    for key, defaults in [('flow', FLOW_DEFAULTS), ('nlm', NLM_DEFAULTS)]:
        values = result.get(key, {})
        if not isinstance(values, dict) or set(values) - set(defaults):
            raise ValueError(f'unknown {key} parameters')
        result[key] = {**defaults, **values}
    flow = result['flow']
    if not 0 < _real(flow['pyr_scale'], 'pyr_scale') < 1:
        raise ValueError('pyr_scale must be in (0, 1)')
    for name in ('levels', 'winsize', 'iterations'):
        _integer(flow[name], name, 1)
    if _integer(flow['poly_n'], 'poly_n') not in (5, 7):
        raise ValueError('poly_n must be 5 or 7')
    if _integer(flow['flags'], 'flags') != 0:
        raise ValueError('only flags=0 is supported')
    if _real(flow['poly_sigma'], 'poly_sigma') <= 0:
        raise ValueError('poly_sigma must be positive')
    for name in ('fb_threshold', 'photo_threshold'):
        _real(flow[name], name)
    nlm = result['nlm']
    _real(nlm['h'], 'h')
    for name in ('template_window', 'search_window'):
        if _integer(nlm[name], name, 1) % 2 == 0:
            raise ValueError(f'{name} must be odd')
    if nlm['search_window'] < nlm['template_window']:
        raise ValueError('search window must contain template window')
    return result


def window_indices(target: int, count: int, k: int) -> tuple[int, ...]:
    """Shift a window at video boundaries; never repeat or omit frames."""
    target = _integer(target, 'target')
    count = _integer(count, 'count', 1)
    k = _integer(k, 'k', 1)
    if k not in K_VALUES or k > count or target >= count:
        raise ValueError('invalid target, frame count or k')
    start = min(max(target - (k - 1) // 2, 0), count - k)
    return tuple(range(start, start + k))


def _quantize(image):
    return np.rint(np.clip(image, 0, 255)).astype(np.uint8)


def _align(frames, target_index, config):
    target = frames[target_index]
    source = cv2.cvtColor(target, cv2.COLOR_BGR2GRAY)
    height, width = source.shape
    grid_x, grid_y = np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))
    parameters = {key: config[key] for key in FLOW_DEFAULTS if key not in ('fb_threshold', 'photo_threshold')}
    aligned = [target.astype(np.float32)]
    fractions = []
    for index, frame in enumerate(frames):
        if index == target_index:
            continue
        neighbor = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        forward = cv2.calcOpticalFlowFarneback(source, neighbor, None, **parameters)
        backward = cv2.calcOpticalFlowFarneback(neighbor, source, None, **parameters)
        map_x, map_y = grid_x + forward[..., 0], grid_y + forward[..., 1]
        reverse = cv2.remap(backward, map_x, map_y, cv2.INTER_LINEAR)
        warped_gray = cv2.remap(neighbor, map_x, map_y, cv2.INTER_LINEAR)
        valid = (np.isfinite(forward).all(axis=2) & np.isfinite(reverse).all(axis=2)
                 & (map_x >= 0) & (map_y >= 0) & (map_x <= width - 1) & (map_y <= height - 1)
                 & (np.linalg.norm(forward + reverse, axis=2) <= config['fb_threshold'])
                 & (np.abs(warped_gray.astype(float) - source) <= config['photo_threshold']))
        warped = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR).astype(np.float32)
        warped[~valid] = np.nan
        aligned.append(warped)
        fractions.append(float(valid.mean()))
    return np.stack(aligned), fractions


def aggregate(frames: list[np.ndarray], target_index: int, config: dict) -> tuple[np.ndarray, dict]:
    """Combine BGR uint8 frames, without mutating inputs or accessing labels."""
    effective = validate_config(config)
    target_index = _integer(target_index, 'target_index')
    if not isinstance(frames, (list, tuple)) or len(frames) != effective['k'] or target_index >= len(frames):
        raise ValueError('frame count or target index mismatch')
    for frame in frames:
        if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8 or frame.ndim != 3
                or frame.shape[2] != 3 or not frame.size or frame.shape != frames[0].shape):
            raise ValueError('frames must be nonempty BGR uint8 arrays of equal shape')
    diagnostic = dict(k=len(frames), target_index=target_index, config=effective)
    target = frames[target_index]
    if len(frames) == 1:
        return target.copy(), diagnostic
    method = effective['method']
    if method == 'nlm':
        neighbors = [index for index in range(len(frames)) if index != target_index]
        middle = len(frames) // 2
        order = neighbors[:middle] + [target_index] + neighbors[middle:]
        converted = [cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb) for frame in frames]
        settings = effective['nlm']
        luminance = cv2.fastNlMeansDenoisingMulti(
            [converted[index][..., 0].copy() for index in order], middle, len(frames),
            h=settings['h'], templateWindowSize=settings['template_window'],
            searchWindowSize=settings['search_window'])
        output = converted[target_index].copy()
        output[..., 0] = luminance
        diagnostic['api_order'] = order
        return cv2.cvtColor(output, cv2.COLOR_YCrCb2BGR), diagnostic
    if method.startswith('aligned_'):
        stack, fractions = _align(frames, target_index, effective['flow'])
        diagnostic['valid_neighbor_fraction'] = fractions
        output = np.nanmean(stack, axis=0) if method == 'aligned_mean' else np.nanmedian(stack, axis=0)
    else:
        stack = np.stack(frames).astype(np.float32)
        if method == 'mean':
            output = stack.mean(axis=0)
        elif method == 'median':
            output = np.median(stack, axis=0)
        else:
            output = stack.max(axis=0) if effective['polarity'] == 'bright' else stack.min(axis=0)
    return _quantize(output), diagnostic
