"""Strict original-class evaluation; class 0 is the primary objective."""
import numpy as np
from scripts.analise.avaliacao_deteccao import Objeto, avaliar
from scripts.analise.agregacao_deteccao import agregar


def evaluated_row(record, boxes, labels):
    if len(boxes) != len(labels): raise ValueError('box/label count mismatch')
    annotations = np.asarray(record['annotations']).reshape(-1, 5)
    expected = [Objeto(i, int(a[0]), *map(float, a[1:])) for i, a in enumerate(annotations)]
    found = [Objeto(i, int(c), *map(float, b)) for i, (b, c) in enumerate(zip(boxes, labels))]
    return {'video_id': record['video_id'], 'frame': record['frame'], 'annotations': annotations.tolist(),
            'boxes': np.asarray(boxes).reshape(-1, 4).tolist(), 'labels': np.asarray(labels).tolist(),
            'evaluation': avaliar(expected, found)}


def summarize(rows):
    return {'aggregate': agregar(r['evaluation'] for r in rows),
            'by_video': {v: agregar(r['evaluation'] for r in rows if r['video_id'] == v)
                         for v in sorted({r['video_id'] for r in rows})}}


def metric(summary): return summary['aggregate']['principal']['por_classe']['0']


def reconstruct(rows):
    return [evaluated_row(r, r['boxes'], r['labels']) for r in rows]
