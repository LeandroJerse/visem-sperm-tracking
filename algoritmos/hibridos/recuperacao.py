"""Opt-in, image-only recovery within a single detector family."""
import numpy as np
from .proposals import generate


def validate_mode(config):
    mode = config.get('recovery', 'none')
    if mode not in ('none', 'polarity', 'local_geometry'):
        raise ValueError('unknown recovery mode')
    return mode


def augment(image, baseline, family, mode, variants):
    """Keep legacy boxes; remove exact duplicates only, preserving recall."""
    if mode == 'none':
        return baseline
    blocks = [baseline]
    for variant in variants:
        for dark in (False, True):
            config = {'family': family, 'dark': dark, **variant}
            blocks.append(generate(image, config))
            if mode == 'local_geometry':
                blocks.append(generate(image, {**config, 'contrast': 'clahe',
                                               'background': True, 'margin': 2}))
    combined = np.concatenate(blocks).reshape(-1, 4)
    if not len(combined):
        return combined
    # Stable ordering matters to downstream tie-breaking; no overlap NMS here.
    _, indices = np.unique(combined, axis=0, return_index=True)
    return combined[np.sort(indices)]
