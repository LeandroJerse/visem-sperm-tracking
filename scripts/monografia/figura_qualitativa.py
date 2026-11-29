"""Qualitative figure of the fair comparison: annotations vs. saved pipeline-track test predictions.

Reads only saved files (no inference). Selection rule fixed before looking at any image:
participants 82 (fold 1, holds class 2) and 29 (fold 0, box-geometry case), the middle
annotated frame of each video, and the 240x180 crop holding the most annotated individuals.

  .venv/Scripts/python.exe -m scripts.monografia.figura_qualitativa
"""
import gzip
import json
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from scripts.comparacao_justa import dados

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT / 'resultados/comparacao_justa/round0/teste'
OUT = ROOT / 'monografia/figs/cj_qualitativa.pdf'
CASES = (('82', 1), ('29', 0))
SYSTEMS = (('limiar_classico', 'Limiarização clássica'), ('blobs_hibrido', 'Blobs híbrido'),
           ('yolo11s', 'YOLO11s'), ('faster_rcnn', 'Faster R-CNN'))
CROP = (240, 180)


def predictions(system: str, fold: int, participant: str) -> dict:
    rows = json.load(gzip.open(TEST / system / f'fold{fold}' / 'predicoes_pipeline.json.gz'))
    return {r['frame_index']: r for r in rows if r['participant'] == participant}


def crop_window(annotations: list) -> tuple:
    """The 240x180 window (20 px steps) holding the most annotated individuals; ties keep the first."""
    centres = np.array([[a[1] + a[3] / 2, a[2] + a[4] / 2] for a in annotations if a[0] in (0, 2)])
    best, where = -1, (0, 0)
    for y0 in range(0, 480 - CROP[1] + 1, 20):
        for x0 in range(0, 640 - CROP[0] + 1, 20):
            inside = int(((centres[:, 0] >= x0 + 10) & (centres[:, 0] < x0 + CROP[0] - 10) &
                          (centres[:, 1] >= y0 + 10) & (centres[:, 1] < y0 + CROP[1] - 10)).sum())
            if inside > best:
                best, where = inside, (x0, y0)
    return where


def draw(ax, image, boxes, x0, y0, colour_of):
    ax.imshow(image[y0:y0 + CROP[1], x0:x0 + CROP[0]], cmap='gray', vmin=0, vmax=255)
    for box in boxes:
        cls, x, y, w, h = box
        ax.add_patch(Rectangle((x - x0, y - y0), w, h, fill=False, lw=0.9, edgecolor=colour_of(cls)))
    ax.set_xlim(0, CROP[0])
    ax.set_ylim(CROP[1], 0)
    ax.set_xticks([])
    ax.set_yticks([])


def main():
    figure = Figure(figsize=(7.2, 2.75))
    axes = figure.subplots(len(CASES), len(SYSTEMS) + 1)
    for row, (participant, fold) in enumerate(CASES):
        per_system = {s: predictions(s, fold, participant) for s, _ in SYSTEMS}
        frames = sorted(per_system[SYSTEMS[0][0]])
        frame = frames[len(frames) // 2]
        annotations = per_system[SYSTEMS[0][0]][frame]['annotations']
        x0, y0 = crop_window(annotations)
        image = dados.frames(participant, 1)[frame]
        if image.ndim == 3:
            image = image.mean(axis=2)
        gt = [a for a in annotations if a[0] in (0, 2)]
        draw(axes[row, 0], image, gt, x0, y0, lambda c: '#00c853' if c == 0 else '#00b8d4')
        axes[row, 0].set_ylabel(f'Part. {participant}\nquadro {frame}', fontsize=7)
        for col, (system, name) in enumerate(SYSTEMS, start=1):
            item = per_system[system][frame]
            boxes = [[0, *b] for b, label in zip(item['boxes'], item['labels']) if label in (0, 2)]
            draw(axes[row, col], image, boxes, x0, y0, lambda c: '#ff6d00')
        if row == 0:
            axes[row, 0].set_title('Anotação', fontsize=8)
            for col, (_, name) in enumerate(SYSTEMS, start=1):
                axes[row, col].set_title(name, fontsize=8)
    figure.subplots_adjust(left=0.06, right=0.995, top=0.92, bottom=0.01, wspace=0.04, hspace=0.06)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUT)
    print('figura', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
