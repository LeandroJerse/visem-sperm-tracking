"""Comparison of the three modern detectors (YOLO11s control, Faster R-CNN, SSDLite-MobileNetV3).

Reads only saved panels, the cycle freeze, training logs and the benchmark; runs
no inference. Main ranking is uncalibrated; calibrated YOLO values appear in a
separate, labelled section. Micro F1 sums TP/FP/FN; macro F1 averages
participant F1 (undefined participants excluded); coverage of small objects is
class-2 localization; cost comes from the benchmark JSON.
"""
from pathlib import Path

from scripts.modernos.yolo.dataset import ROOT, digest, read, save

PARTICIPANTS = {'selection': {'13', '29', '52', '54'}, 'final': {'14', '24', '38', '82'},
                'selection_images': {'13', '29', '52', '54'}}


def counts(metrics: dict) -> tuple:
    return metrics['tp'], metrics['fp'], metrics['fn']


def reconcile(summary: dict):
    """Participant TP/FP/FN must add up to the aggregate."""
    total = [0, 0, 0]
    for value in summary['by_participant'].values():
        for i, x in enumerate(counts(value['por_grupo']['individuos'])):
            total[i] += x
    if tuple(total) != counts(summary['aggregate']['por_grupo']['individuos']):
        raise ValueError('participant counts do not reconcile with the aggregate')


def f1_from(tp: int, fp: int, fn: int):
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else None


def macro_f1(summary: dict):
    values = [f1_from(*counts(v['por_grupo']['individuos'])) for v in summary['by_participant'].values()]
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def require_participants(summary: dict, expected: set):
    if set(summary['by_participant']) != set(expected):
        raise ValueError('partial panel: participants differ from the planned set')
