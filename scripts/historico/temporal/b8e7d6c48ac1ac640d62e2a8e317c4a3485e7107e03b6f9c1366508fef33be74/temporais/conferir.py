"""Read-only source audit. No detector, model fitting or metric selection."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

import cv2
import numpy as np

from .frames import clear_cache, read_window, DECODER_ID
from .inventario import build_inventory


def audit(root: Path, output: Path) -> dict:
    root, output = Path(root).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = build_inventory(root)
    (output/'inventario.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    checks = []
    worst = None
    try:
        for sample in sorted(manifest['samples'], key=lambda row:(row['participant'], row['frame_index'])):
            frames, local, indices = read_window(sample, 9)
            exported = cv2.imread(sample['image_path'])
            if exported is None or exported.shape != frames[local].shape:
                raise ValueError(f'image/video geometry mismatch: {sample["id"]}')
            differences = [float(np.abs(frame.astype(np.float32)-exported).mean()) for frame in frames]
            best = min(range(len(differences)), key=lambda index: differences[index])
            check = dict(id=sample['id'], split=sample['split'], frame_index=sample['frame_index'],
                         source_indices=indices, target_index=local, target_mae=differences[local],
                         lowest_mae_index=indices[best], lowest_mae=differences[best],
                         temporal_span_seconds=(len(indices)-1)/sample['fps'],
                         exact_target_match=bool(np.array_equal(exported, frames[local])))
            checks.append(check)
            if worst is None or check['target_mae'] > worst[0]:
                worst = (check['target_mae'], sample['id'], exported.copy(), frames[local].copy())
    finally:
        clear_cache()
    if worst:
        panel = np.hstack([worst[2], worst[3]])
        if not cv2.imwrite(str(output/'conferencia_maior_diferenca.png'), panel):
            raise ValueError('could not save inspection panel')
    report = dict(status='structural_checks_complete', decoder_id=DECODER_ID, opencv=cv2.__version__,
                  samples=len(checks), videos=len(manifest['videos']),
                  partitions=dict(Counter(row['split'] for row in manifest['samples'])),
                  video_annotation_files=sum(len(row.get('annotations',[])) for row in manifest['videos']),
                  target_not_lowest_mae=sum(row['lowest_mae'] < row['target_mae'] for row in checks),
                  max_target_mae=max(row['target_mae'] for row in checks),
                  inspection_sample=worst[1] if worst else None,
                  note='MAE is a correspondence diagnostic, not detection F1 or proof of annotation completeness. Final video pixels were not evaluated.',
                  checks=checks)
    (output/'conferencia.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    output = args.root/'resultados/conferencia_temporal'/('batch__'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    report = audit(args.root, output)
    print(json.dumps(dict(output=str(output), **{key:value for key,value in report.items() if key!='checks'}), ensure_ascii=False))


if __name__ == '__main__':
    main()
