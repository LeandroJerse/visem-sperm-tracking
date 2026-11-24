"""Training/validation data for the Torchvision detectors (Faster R-CNN, SSDLite).

Reads the hash-verified YOLO derivative (same 1,312/444 frames) and rebuilds
each target from the ORIGINAL annotation with the project mapping: classes 0
and 2 become one foreground label (1); clusters (1) are not targets and get no
ignore mask. Nothing is written next to originals. Inference never imports
this module: detectors receive only image, configuration and weights.
"""
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import torch

from scripts.modernos.yolo.dataset import OUTPUT, convert_labels, read, verify_artifacts
from scripts.temporais.inventario import PARTITIONS, read_annotations

MANIFEST = OUTPUT / 'manifesto.json'
EXPECTED_COUNTS = {'train': 1312, 'validation': 444}
FOREGROUND = 1  # Torchvision convention: 0 is background
FORBIDDEN = PARTITIONS['selection'] | PARTITIONS['final']


def original_to_target(rows: list, width: int, height: int) -> dict:
    """Original normalized rows [class, cx, cy, w, h] -> Torchvision target in original pixels."""
    boxes = []
    for _, x, y, w, h in convert_labels(rows):
        x1, y1 = max(0., (x - w / 2) * width), max(0., (y - h / 2) * height)
        x2, y2 = min(float(width), (x + w / 2) * width), min(float(height), (y + h / 2) * height)
        if x2 <= x1 or y2 <= y1:
            raise ValueError('degenerate target box')
        boxes.append([x1, y1, x2, y2])
    return dict(boxes=torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                labels=torch.full((len(boxes),), FOREGROUND, dtype=torch.int64))


def check_partition(samples: list, split: str) -> None:
    """Refuse any sample outside the fixed participant split; selection/final never enter."""
    allowed = PARTITIONS[split]
    for sample in samples:
        participant = str(sample['participant'])
        if participant in FORBIDDEN or participant not in allowed or sample['split'] != split:
            raise ValueError(f'participant {participant} not allowed in {split}')


def horizontal_flip(image: torch.Tensor, target: dict) -> tuple:
    """Mirror CHW image and XYXY boxes; returns new objects."""
    width = image.shape[-1]
    boxes = target['boxes'].clone()
    if len(boxes):
        boxes[:, [0, 2]] = width - target['boxes'][:, [2, 0]]
    return image.flip(-1), dict(target, boxes=boxes)


def read_image(path) -> torch.Tensor:
    """PNG (OpenCV BGR) -> float RGB CHW tensor in [0, 1], the Torchvision input contract."""
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f'unreadable image {path}')
    return bgr_to_tensor(image)


def bgr_to_tensor(image: np.ndarray) -> torch.Tensor:
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1).float().div(255.)


def audit_samples(manifest: dict, expected: dict = EXPECTED_COUNTS) -> dict:
    """Counts, participants and identity of the samples; any difference is an error, never resampled."""
    samples = manifest['samples']
    ids = [s['id'] for s in samples]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicated sample ids')
    counts = dict(Counter(s['split'] for s in samples))
    if {k: v for k, v in counts.items() if v} != {k: v for k, v in expected.items() if v}:
        raise ValueError(f'sample counts {counts} differ from {expected}')
    participants = {split: sorted({str(s['participant']) for s in samples if s['split'] == split}) for split in counts}
    for split in counts:
        check_partition([s for s in samples if s['split'] == split], split)
    return dict(counts=counts, participants=participants, samples_total=len(ids))


class DetectionDataset(torch.utils.data.Dataset):
    """Verified frames of one split; targets from original annotations (0/2 -> foreground)."""

    def __init__(self, split: str, flip_probability: float = 0., seed: int = 42, manifest_path: Path = MANIFEST):
        manifest = read(manifest_path)
        verify_artifacts(manifest['artifacts'])
        self.samples = [s for s in manifest['samples'] if s['split'] == split]
        check_partition(self.samples, split)
        self.flip_probability = flip_probability
        self.generator = torch.Generator().manual_seed(seed)

    def __len__(self):
        return len(self.samples)

    def target(self, sample: dict) -> dict:
        rows = read_annotations(Path(sample['annotation_path']))
        target = original_to_target(rows, sample['width'], sample['height'])
        derived = [line.split() for line in Path(sample['label_path']).read_text(encoding='utf-8').splitlines() if line.strip()]
        if len(derived) != len(target['boxes']):
            raise ValueError(f'derived YOLO label differs from original mapping: {sample["id"]}')
        return target

    def __getitem__(self, index: int):
        sample = self.samples[index]
        image, target = read_image(sample['image_path']), self.target(sample)
        if tuple(image.shape[1:]) != (sample['height'], sample['width']):
            raise ValueError('image geometry differs from manifest')
        if self.flip_probability and torch.rand(1, generator=self.generator).item() < self.flip_probability:
            image, target = horizontal_flip(image, target)
        return image, target, sample['id']


def collate(batch):
    return tuple(zip(*batch))


def audit_real_data(destination: Path) -> dict:
    """Task A check: same samples/hashes/counts as the YOLO control; every target rebuilt and compared."""
    import json
    from datetime import datetime, timezone
    from scripts.modernos.yolo.dataset import digest
    manifest = read(MANIFEST)
    verify_artifacts(manifest['sources'])
    verify_artifacts(manifest['artifacts'])
    audit = audit_samples(manifest)
    boxes = Counter()
    clusters = Counter()
    for split in ('train', 'validation'):
        data = DetectionDataset(split)
        for sample in data.samples:
            boxes[split] += len(data.target(sample)['boxes'])
            clusters[split] += sum(1 for r in read_annotations(Path(sample['annotation_path'])) if r[0] == 1)
    report = dict(schema=1, checked_at=datetime.now(timezone.utc).isoformat(), manifest=str(MANIFEST),
                  manifest_sha256=digest(MANIFEST), sources_verified=len(manifest['sources']),
                  artifacts_verified=len(manifest['artifacts']), **audit,
                  target_boxes=dict(boxes), excluded_cluster_boxes=dict(clusters),
                  exclusions_from_yolo_manifest=len(manifest['exclusions']),
                  mapping={'0': FOREGROUND, '2': FOREGROUND, '1': None}, background_label=0,
                  derived_label_counts_match_original=True, historically_exposed=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', type=Path, required=True, help='JSON destination of the data audit')
    print(audit_real_data(parser.parse_args().audit))
