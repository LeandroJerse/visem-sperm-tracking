"""Box-size calibration toward a fixed reference, preserving each box centre.

Post-processing only: receives boxes and configuration, never annotations.
The reference size must be estimated beforehand from training participants.
"""
from math import isfinite


def validate_config(config: dict) -> dict:
    """Return a normalized copy of the calibration configuration."""
    alpha = float(config['alpha'])
    width, height = (float(v) for v in config['reference_size'])
    image_width, image_height = (float(v) for v in config['image_size'])
    if not 0.0 <= alpha <= 1.0:
        raise ValueError('alpha must be within [0, 1]')
    if not all(isfinite(v) and v > 0 for v in (width, height, image_width, image_height)):
        raise ValueError('reference and image sizes must be finite and positive')
    return dict(alpha=alpha, reference_size=[width, height], image_size=[image_width, image_height])


def calibrate(boxes: list, config: dict) -> list:
    """Shrink box sizes toward the reference: size' = ref + alpha * (size - ref).

    Boxes are [x, y, width, height] in pixels, origin at the top-left corner.
    alpha = 1 is the control and returns the boxes unchanged; alpha = 0 yields
    the reference size. For alpha < 1 the resized box is clipped to the image,
    so a box near the border keeps its centre only before clipping.
    """
    config = validate_config(config)
    alpha = config['alpha']
    ref_w, ref_h = config['reference_size']
    image_w, image_h = config['image_size']
    result = []
    for box in boxes:
        if len(box) != 4:
            raise ValueError('box must be [x, y, width, height]')
        x, y, w, h = (float(v) for v in box)
        if not all(isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
            raise ValueError('box must be finite with positive size')
        if alpha == 1.0:
            result.append([x, y, w, h])
            continue
        cx, cy = x + w / 2, y + h / 2
        new_w = ref_w + alpha * (w - ref_w)
        new_h = ref_h + alpha * (h - ref_h)
        left, right = max(0.0, cx - new_w / 2), min(image_w, cx + new_w / 2)
        top, bottom = max(0.0, cy - new_h / 2), min(image_h, cy + new_h / 2)
        if right <= left or bottom <= top:
            raise ValueError('box centre lies outside the image')
        result.append([left, top, right - left, bottom - top])
    return result
