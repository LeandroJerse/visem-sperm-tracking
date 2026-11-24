"""Shared inference utilities for the Torchvision detectors (Faster R-CNN, SSDLite).

Contract: an OpenCV BGR frame in, project rows out (XYWH pixels of the original
frame, label 0 meaning "individual 0/2 without subtype", scores in [0, 1]).
Torchvision uses 0 for background and 1 for the single foreground class; any
other label is an error, never an individual. No annotations are read here.
"""
import hashlib
import math
from pathlib import Path

import cv2
import numpy as np
import torch

FOREGROUND = 1
PROJECT_LABEL = 0


def bgr_to_tensor(image: np.ndarray) -> torch.Tensor:
    """OpenCV BGR uint8 HxWx3 -> float RGB CHW in [0, 1]; the model normalizes internally."""
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1).float().div(255.)


def to_project_output(raw: dict, width: int, height: int, cap: int, confidence: float = 0.) -> dict:
    """Validate one Torchvision output and translate it to the evaluator contract.

    Boxes are clipped to the frame; boxes without area after clipping are dropped
    and counted. Scores filter is inclusive (score >= confidence), like the YOLO grid.
    """
    boxes = raw['boxes'].detach().cpu().double().numpy().reshape(-1, 4)
    scores = raw['scores'].detach().cpu().double().numpy().reshape(-1)
    labels = raw['labels'].detach().cpu().numpy().reshape(-1)
    if not len(boxes) == len(scores) == len(labels):
        raise ValueError('box/score/label length mismatch')
    if len(labels) and np.any(labels != FOREGROUND):
        raise ValueError('non-foreground label in detector output')
    if not np.all(np.isfinite(boxes)) or not np.all(np.isfinite(scores)):
        raise ValueError('non-finite detector output')
    if np.any((scores < 0) | (scores > 1)):
        raise ValueError('score outside [0, 1]')
    if np.any(boxes[:, 2] < boxes[:, 0]) or np.any(boxes[:, 3] < boxes[:, 1]):
        raise ValueError('inverted box')
    if len({(tuple(b), s) for b, s in zip(boxes.round(4).tolist(), scores.round(6).tolist())}) != len(boxes):
        raise ValueError('duplicated detection after post-processing')
    at_cap = len(boxes) >= cap
    clipped = boxes.copy()
    clipped[:, [0, 2]] = clipped[:, [0, 2]].clip(0, width)
    clipped[:, [1, 3]] = clipped[:, [1, 3]].clip(0, height)
    valid = (clipped[:, 2] > clipped[:, 0]) & (clipped[:, 3] > clipped[:, 1])
    order = [i for i in np.argsort(-scores, kind='stable') if valid[i] and scores[i] >= confidence]
    return dict(boxes=[[float(clipped[i, 0]), float(clipped[i, 1]), float(clipped[i, 2] - clipped[i, 0]),
                        float(clipped[i, 3] - clipped[i, 1])] for i in order],
                labels=[PROJECT_LABEL] * len(order), scores=[float(scores[i]) for i in order],
                label_semantics='individual_only', at_detection_cap=bool(at_cap),
                dropped_outside_frame=int((~valid).sum()))


def sha256(path) -> str:
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pretrained_state(weights_enum, directory: Path) -> dict:
    """Ensure official COCO weights are cached (hash-checked) in a project folder; returns provenance.

    Sets the torch.hub directory so that the official builder loads this same file."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    torch.hub.set_dir(str(directory))
    weights_enum.get_state_dict(progress=False, check_hash=True)
    file = directory / 'checkpoints' / Path(weights_enum.url).name
    meta = {k: v for k, v in weights_enum.meta.items() if k != 'categories'}
    return dict(enum=f'{type(weights_enum).__name__}.{weights_enum.name}', url=weights_enum.url,
                       file=str(file), sha256=sha256(file), meta=meta,
                       license_note='torchvision code BSD-3-Clause; weights trained on COCO 2017 per official docs')


class TorchvisionDetector:
    """Image + configuration + weights -> project rows. Subclasses provide build_model/INFERENCE."""

    INFERENCE: dict = {}

    def __init__(self, model: torch.nn.Module, device: str = 'cuda'):
        self.device = torch.device(device)
        self.model = model.to(self.device).eval()

    @classmethod
    def from_model(cls, model, device='cuda'):
        return cls(model, device)

    @torch.inference_mode()
    def raw(self, images: list) -> list:
        tensors = [bgr_to_tensor(image).to(self.device) for image in images]
        return self.model(tensors)

    def predict(self, image: np.ndarray, confidence: float = .01) -> dict:
        return self.predict_batch([image], confidence)[0]

    def predict_batch(self, images: list, confidence: float = .01) -> list:
        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError('invalid confidence')
        outputs = self.raw(images)
        return [to_project_output(out, image.shape[1], image.shape[0], self.INFERENCE['detections_per_img'], confidence)
                for out, image in zip(outputs, images)]
