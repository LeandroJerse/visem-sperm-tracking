"""Exploratory read-only geometry diagnosis of saved boxes (no inference, no project writes).

Usage: diag_geom.py yolo <batch_dir> | json <predicoes.json>
Oracle variants use ground truth and are upper bounds for diagnosis only,
never candidate detectors.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(r"C:/Users/leand/Documents/ufu/2026_01/TCC/my_tcc")
BASE = ROOT / "bases_de_dados/visem_tracking/dataset/Train"
W, H = 640, 480


def load_gt(video, frame):
    path = BASE / str(video) / "labels" / f"{video}_frame_{frame}.txt"
    rows = []
    for line in path.read_text().split("\n"):
        parts = line.split()
        if len(parts) == 5:
            c, cx, cy, w, h = parts
            w, h = float(w) * W, float(h) * H
            rows.append((int(c), float(cx) * W - w / 2, float(cy) * H - h / 2, w, h))
    return np.array(rows, dtype=float).reshape(-1, 5)


def frames_yolo(batch):
    dets = defaultdict(list)
    with open(Path(batch) / "csv_individuos/deteccoes.csv", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            dets[(int(row["video"]), int(row["quadro"]))].append(
                [float(row[k]) for k in ("x", "y", "largura", "altura")])
    with open(Path(batch) / "csv_individuos/por_quadro.csv", encoding="utf-8-sig") as fh:
        keys = [(int(r["video"]), int(r["quadro"])) for r in csv.DictReader(fh, delimiter=";")]
    for video, frame in keys:
        yield video, load_gt(video, frame), np.array(dets.get((video, frame), []), dtype=float).reshape(-1, 4)


def frames_json(path):
    for rec in json.load(open(path, encoding="utf-8")):
        gt = np.array(rec["annotations"], dtype=float).reshape(-1, 5)
        yield int(rec["participant"]), gt, np.array(rec["boxes"], dtype=float).reshape(-1, 4)


def iou_matrix(a, b):
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]
    bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih
    union = (a[:, 2] * a[:, 3])[:, None] + (b[:, 2] * b[:, 3])[None] - inter
    return inter / np.maximum(union, 1e-12)


def match(score, valid):
    if score.size == 0:
        return []
    big = score.shape[0] * score.shape[1] + 1
    r, c = linear_sum_assignment(-np.where(valid, big + score, 0.0))
    return [(i, j) for i, j in zip(r, c) if valid[i, j]]


def centers(b):
    return b[:, 0] + b[:, 2] / 2, b[:, 1] + b[:, 3] / 2


def f1(tp, fp, fn):
    return 2 * tp / max(2 * tp + fp + fn, 1)


def main(kind, source):
    frames = list(frames_yolo(source) if kind == "yolo" else frames_json(source))
    acc = defaultdict(lambda: defaultdict(int))
    geo = defaultdict(lambda: defaultdict(list))
    # pass 1: baseline, decomposition and pair geometry
    for video, gt, d in frames:
        ind = gt[gt[:, 0] != 1][:, 1:]
        cls = gt[gt[:, 0] != 1][:, 0]
        iou = iou_matrix(ind, d)
        s = acc[video]
        s["gt"] += len(ind)
        s["det"] += len(d)
        for thr in (0.5, 0.3):
            s[f"tp@{thr}"] += len(match(iou, iou >= thr))
        pairs = match(iou, iou >= 0.5)
        mg, md = {i for i, _ in pairs}, {j for _, j in pairs}
        for i in range(len(ind)):
            c = int(cls[i])
            s[f"gt_c{c}"] += 1
            if i in mg:
                s[f"tp_c{c}"] += 1
            else:
                best = iou[i].max() if iou.shape[1] else 0.0
                s["fn_none" if best < 0.1 else "fn_weak" if best < 0.3 else "fn_near" if best < 0.5 else "fn_dup"] += 1
        for j in range(len(d)):
            if j not in md:
                best = iou[:, j].max() if iou.shape[0] else 0.0
                s["fp_none" if best < 0.1 else "fp_weak" if best < 0.3 else "fp_near" if best < 0.5 else "fp_dup"] += 1
        if len(ind) and len(d):
            gx, gy = centers(ind)
            dx, dy = centers(d)
            dist = np.hypot(gx[:, None] - dx[None], gy[:, None] - dy[None])
            s["tp_dist10"] += len(match(-dist / 1000.0, dist <= 10))
            for i, j in match(iou, iou >= 0.1):
                g = geo[video]
                g["rw"].append(d[j, 2] / ind[i, 2])
                g["rh"].append(d[j, 3] / ind[i, 3])
                g["dx"].append(dx[j] - gx[i])
                g["dy"].append(dy[j] - gy[i])
                g["gw"].append(ind[i, 2])
                g["gh"].append(ind[i, 3])
                g["dw"].append(d[j, 2])
                g["dh"].append(d[j, 3])
    med = {v: {k: float(np.median(x)) for k, x in g.items()} for v, g in geo.items()}
    allg = {k: float(np.median(np.concatenate([np.asarray(g[k]) for g in geo.values()]))) for k in ("rw", "rh", "gw", "gh")}
    # pass 2: oracle rescaling about detection centre (diagnostic upper bounds)
    for video, gt, d in frames:
        ind = gt[gt[:, 0] != 1][:, 1:]
        s = acc[video]
        if not len(d) or video not in med:
            continue
        cx, cy = centers(d)
        m = med[video]
        variants = {
            "oracle_video_scale": (d[:, 2] / m["rw"], d[:, 3] / m["rh"]),
            "oracle_video_fixed": (np.full(len(d), m["gw"]), np.full(len(d), m["gh"])),
            "global_scale": (d[:, 2] / allg["rw"], d[:, 3] / allg["rh"]),
            "global_fixed": (np.full(len(d), allg["gw"]), np.full(len(d), allg["gh"])),
        }
        for name, (w, h) in variants.items():
            b = np.stack([cx - w / 2, cy - h / 2, w, h], axis=1)
            io = iou_matrix(ind, b)
            s[f"tp_{name}"] += len(match(io, io >= 0.5))
    total = defaultdict(int)
    for s in acc.values():
        for k, v in s.items():
            total[k] += v
    acc["TOTAL"] = total
    for video, s in acc.items():
        gt_n, det_n = s["gt"], s["det"]
        line = lambda tp: f"TP {tp} P {tp/max(det_n,1):.3f} R {tp/max(gt_n,1):.3f} F1 {f1(tp, det_n-tp, gt_n-tp):.4f}"
        print(f"\n=== {video} === GT {gt_n} det {det_n} | c2 {s['tp_c2']}/{s['gt_c2']}")
        print("  IoU>=0.5       :", line(s["tp@0.5"]))
        print("  IoU>=0.3       :", line(s["tp@0.3"]))
        print("  centre<=10px   :", line(s["tp_dist10"]))
        for name in ("oracle_video_scale", "oracle_video_fixed", "global_scale", "global_fixed"):
            print(f"  {name:<19}:", line(s[f"tp_{name}"]), "(IoU>=0.5)")
        fn, fp = max(gt_n - s["tp@0.5"], 1), max(det_n - s["tp@0.5"], 1)
        print("  FN: " + " ".join(f"{k} {s['fn_'+k]/fn:.1%}" for k in ("none", "weak", "near", "dup"))
              + " | FP: " + " ".join(f"{k} {s['fp_'+k]/fp:.1%}" for k in ("none", "weak", "near", "dup")))
        if video in med:
            m = med[video]
            g = geo[video]
            cd = np.hypot(g["dx"], g["dy"])
            print(f"  pairs>=0.1: det/gt w {m['rw']:.2f} h {m['rh']:.2f} | gt {m['gw']:.0f}x{m['gh']:.0f} det {m['dw']:.0f}x{m['dh']:.0f} "
                  f"| bias dx {m['dx']:+.1f} dy {m['dy']:+.1f} | centre dist p50/p90 {np.percentile(cd,50):.1f}/{np.percentile(cd,90):.1f} "
                  f"| gt w IQR {np.percentile(g['gw'],25):.0f}-{np.percentile(g['gw'],75):.0f} h IQR {np.percentile(g['gh'],25):.0f}-{np.percentile(g['gh'],75):.0f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
