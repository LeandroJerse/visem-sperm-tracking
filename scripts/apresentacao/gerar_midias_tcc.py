"""Short H.264 clips for the defence presentation, drawn from saved fair-comparison results.

No inference: boxes come from the saved pipeline-track test predictions; trajectories are
re-run with the deterministic tracker and the condition chosen on internal validation.
Fixed selection rules (set before rendering): participants 82 (fold 1) and 29 (fold 0) for the
same-clip comparison, plus each system's best test participant (highest pipeline F1);
a 6-second window starting 150 frames before the middle annotated frame.

  .venv/Scripts/python.exe -m scripts.apresentacao.gerar_midias_tcc
"""
import gzip
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

from algoritmos.rastreamento.rastreador import Tracker
from scripts.comparacao_justa import dados

ROOT = Path(__file__).resolve().parents[2]
ROUND = ROOT / 'resultados/comparacao_justa/round0'
OUT = ROOT / 'apresentacao/assets/video'
CASES = (('82', 1), ('29', 0))
SYSTEMS = ('limiar_classico', 'blobs_classico', 'watershed_classico', 'limiar_hibrido', 'blobs_hibrido',
           'watershed_hibrido', 'yolo11s', 'faster_rcnn', 'ssdlite_mobilenet')
SECONDS = 6
SCALE = 1.5
GT = (90, 200, 60)          # BGR: green
GT_SMALL = (230, 190, 40)   # BGR: cyan-ish for class 2
DET = (40, 140, 255)        # BGR: orange


def load_rows(system, fold, participant):
    rows = json.load(gzip.open(ROUND / 'teste' / system / f'fold{fold}' / 'predicoes_pipeline.json.gz'))
    return {r['frame_index']: r for r in rows if r['participant'] == participant}


def window(participant):
    frames = sorted(dados.annotated_frames(participant))
    middle = frames[len(frames) // 2]
    fps = round(dados.video_info(participant).get('fps', 49))
    start = max(frames[0], middle - 150)
    run = [f for f in frames if start <= f < start + SECONDS * fps]
    return run, fps


def canvas(image):
    if image.ndim == 2:
        image = cv2.cvtColor(np.ascontiguousarray(image), cv2.COLOR_GRAY2BGR)
    else:
        image = np.ascontiguousarray(image)
    return cv2.resize(image, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_LINEAR)


def rect(img, box, colour, thickness):
    x, y, w, h = (np.asarray(box, float) * SCALE).round().astype(int)
    cv2.rectangle(img, (x, y), (x + w, y + h), colour, thickness, cv2.LINE_AA)


def encode(frames, fps, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    h, w = frames[0].shape[:2]
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps),
           '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '27', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
           '-an', str(target)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in frames:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError('ffmpeg failed: ' + str(target))
    cv2.imwrite(str(target.with_suffix('.jpg')), frames[0], [cv2.IMWRITE_JPEG_QUALITY, 82])
    print(target.relative_to(ROOT), f'{target.stat().st_size / 1e6:.2f} MB')


def colour_of(identity):
    rng = np.random.default_rng(abs(hash(str(identity))) % (2 ** 32))
    hue = int(rng.integers(0, 180))
    return tuple(int(c) for c in cv2.cvtColor(np.uint8([[[hue, 200, 255]]]), cv2.COLOR_HSV2BGR)[0, 0])


def main():
    manifest = {}
    for participant, fold in CASES:
        run, fps = window(participant)
        video = dados.frames(participant, 1)
        rows = {s: load_rows(s, fold, participant) for s in SYSTEMS}
        annotations = rows[SYSTEMS[0]]
        manifest[participant] = dict(fold=fold, frames=[run[0], run[-1]], fps=fps, systems={})
        # raw and annotation clips
        raw, gt = [], []
        for f in run:
            base = canvas(video[f])
            raw.append(base.copy())
            for a in annotations[f]['annotations']:
                if a[0] in (0, 2):
                    rect(base, a[1:], GT if a[0] == 0 else GT_SMALL, 1)
            gt.append(base)
        encode(raw, fps, OUT / f'p{participant}_original.mp4')
        encode(gt, fps, OUT / f'p{participant}_anotacao.mp4')
        # one clip per system: annotation (thin) + detections
        for system in SYSTEMS:
            out = []
            for f in run:
                base = canvas(video[f])
                for a in annotations[f]['annotations']:
                    if a[0] in (0, 2):
                        rect(base, a[1:], GT if a[0] == 0 else GT_SMALL, 1)
                item = rows[system][f]
                for box, label in zip(item['boxes'], item['labels']):
                    if label in (0, 2):
                        rect(base, box, DET, 2)
                out.append(base)
            encode(out, fps, OUT / f'p{participant}_{system}.mp4')
            manifest[participant]['systems'][system] = f'assets/video/p{participant}_{system}.mp4'
        # trajectories of Faster R-CNN with its validation-chosen condition, trails of 25 frames
        for system in ('faster_rcnn', 'yolo11s'):
            spec = json.load(open(ROUND / 'rastreamento' / system / f'fold{fold}.json', encoding='utf-8'))
            tracker = Tracker(spec['conditions'][spec['winner']])
            trails, out = {}, []
            for f in run:
                item = rows[system][f]
                keep = [i for i, label in enumerate(item['labels']) if label in (0, 2)]
                scores = item['scores'] or [1.0] * len(item['labels'])
                tracks = tracker.update([item['boxes'][i] for i in keep], [scores[i] for i in keep])
                base = canvas(video[f])
                for identity, box in tracks:
                    c = (box[0] + box[2] / 2, box[1] + box[3] / 2)
                    trails.setdefault(identity, []).append(c)
                    trails[identity] = trails[identity][-25:]
                    colour = colour_of(identity)
                    pts = (np.asarray(trails[identity]) * SCALE).round().astype(np.int32)
                    if len(pts) > 1:
                        cv2.polylines(base, [pts], False, colour, 2, cv2.LINE_AA)
                    rect(base, box, colour, 2)
                out.append(base)
            encode(out, fps, OUT / f'p{participant}_trajetorias_{system}.mp4')
            manifest[participant][f'tracks_{system}'] = spec['winner']
    manifest['melhor_caso'] = best_cases()
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


def fold_of(participant: str) -> int:
    from scripts.comparacao_justa import plano
    return next(i for i, f in enumerate(plano.load()['folds']) if participant in f['test'])


def system_clip(participant, fold, system, run, fps, video, annotations):
    rows = load_rows(system, fold, participant)
    out = []
    for f in run:
        base = canvas(video[f])
        for a in annotations[f]['annotations']:
            if a[0] in (0, 2):
                rect(base, a[1:], GT if a[0] == 0 else GT_SMALL, 1)
        for box, label in zip(rows[f]['boxes'], rows[f]['labels']):
            if label in (0, 2):
                rect(base, box, DET, 2)
        out.append(base)
    encode(out, fps, OUT / f'p{participant}_{system}.mp4')


def best_cases() -> dict:
    """Each system's best test participant (highest pipeline F1); same fixed 6-second window rule."""
    synthesis = json.load(open(ROUND / 'sintese.json', encoding='utf-8'))['results']
    best = {}
    for system in SYSTEMS:
        per = synthesis[system]['pipeline']['by_participant']
        participant = max(per, key=lambda p: per[p]['f1'] or 0)
        best[system] = dict(participant=participant, f1=per[participant]['f1'], fold=fold_of(participant))
    done_cases = {p for p, _ in CASES}
    for participant in sorted({b['participant'] for b in best.values()}):
        fold = fold_of(participant)
        run, fps = window(participant)
        video = dados.frames(participant, 1)
        annotations = load_rows(SYSTEMS[0], fold, participant)
        if participant not in done_cases:
            gt = []
            for f in run:
                base = canvas(video[f])
                for a in annotations[f]['annotations']:
                    if a[0] in (0, 2):
                        rect(base, a[1:], GT if a[0] == 0 else GT_SMALL, 1)
                gt.append(base)
            encode(gt, fps, OUT / f'p{participant}_anotacao.mp4')
        for system, b in best.items():
            if b['participant'] == participant and participant not in done_cases:
                system_clip(participant, fold, system, run, fps, video, annotations)
    return best


if __name__ == '__main__':
    import sys
    if '--melhores' in sys.argv:
        path = OUT / 'manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['melhor_caso'] = best_cases()
        path.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    else:
        main()
