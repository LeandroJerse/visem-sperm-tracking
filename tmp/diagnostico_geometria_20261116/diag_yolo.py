"""Exploratory read-only diagnosis of saved YOLO boxes (no inference, no project writes).

Decomposes FN/FP of the frozen YOLO run by geometry, using saved detections and
original labels. Not a project metric; results only inform hypotheses.
"""
import csv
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


def iou_matrix(a, b):
    """a, b: arrays of x, y, w, h (top-left). Returns len(a) x len(b)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ax2, ay2 = a[:, 0] + a[:, 2], a[:, 1] + a[:, 3]
    bx2, by2 = b[:, 0] + b[:, 2], b[:, 1] + b[:, 3]
    iw = np.clip(np.minimum(ax2[:, None], bx2[None]) - np.maximum(a[:, 0][:, None], b[:, 0][None]), 0, None)
    ih = np.clip(np.minimum(ay2[:, None], by2[None]) - np.maximum(a[:, 1][:, None], b[:, 1][None]), 0, None)
    inter = iw * ih
    union = (a[:, 2] * a[:, 3])[:, None] + (b[:, 2] * b[:, 3])[None] - inter
    return inter / np.maximum(union, 1e-12)


def match(iou, thr):
    """Max-cardinality then max-IoU exclusive matching (same objective as project)."""
    if iou.size == 0:
        return []
    valid = iou >= thr
    big = iou.shape[0] * iou.shape[1] + 1
    score = np.where(valid, big + iou, 0.0)
    r, c = linear_sum_assignment(-score)
    return [(i, j) for i, j in zip(r, c) if valid[i, j]]


def main(batch, xy_is_center):
    dets = defaultdict(list)
    with open(batch / "csv_individuos/deteccoes.csv", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            x, y, w, h = (float(row[k]) for k in ("x", "y", "largura", "altura"))
            if xy_is_center:
                x, y = x - w / 2, y - h / 2
            dets[(int(row["video"]), int(row["quadro"]))].append((x, y, w, h, float(row["confianca"]), row["resultado"]))
    stats = defaultdict(lambda: defaultdict(int))
    sizes = defaultdict(list)
    conf_fp, conf_tp = defaultdict(list), defaultdict(list)
    for (video, frame), rows in sorted(dets.items()):
        gt = load_gt(video, frame)
        d = np.array([r[:4] for r in rows], dtype=float).reshape(-1, 4)
        labels = [r[5] for r in rows]
        ind = gt[gt[:, 0] != 1]
        clu = gt[gt[:, 0] == 1]
        iou = iou_matrix(ind[:, 1:], d)
        s = stats[video]
        for thr in (0.5, 0.4, 0.3):
            pairs = match(iou, thr)
            s[f"tp@{thr}"] += len(pairs)
            s[f"fp@{thr}"] += len(d) - len(pairs)
            s[f"fn@{thr}"] += len(ind) - len(pairs)
        pairs = match(iou, 0.5)
        s["tp_csv"] += sum(1 for l in labels if l == "TP")
        matched_gt = {i for i, _ in pairs}
        matched_d = {j for _, j in pairs}
        for i in range(len(ind)):
            cls = int(ind[i, 0])
            side = float(np.sqrt(ind[i, 3] * ind[i, 4]))
            sizes[(video, cls)].append(side)
            bucket = "lt12" if side < 12 else "12-16" if side < 16 else "16-22" if side < 22 else "ge22"
            s[f"gt_c{cls}"] += 1
            s[f"gt_{bucket}"] += 1
            if i in matched_gt:
                s[f"tp_c{cls}"] += 1
                s[f"tp_{bucket}"] += 1
                continue
            best = iou[i].max() if iou.shape[1] else 0.0
            kind = "none" if best < 0.1 else "weak" if best < 0.3 else "near" if best < 0.5 else "dup"
            s[f"fn_{kind}"] += 1
            s[f"fn_c{cls}_{kind}"] += 1
        iou_clu = iou_matrix(clu[:, 1:], d)
        for j in range(len(d)):
            if j in matched_d:
                conf_tp[video].append(rows[j][4])
                continue
            conf_fp[video].append(rows[j][4])
            best_ind = iou[:, j].max() if iou.shape[0] else 0.0
            best_clu = iou_clu[:, j].max() if iou_clu.shape[0] else 0.0
            # containment of detection inside a cluster box
            inside = 0.0
            if len(clu):
                cx, cy = d[j, 0] + d[j, 2] / 2, d[j, 1] + d[j, 3] / 2
                inside = float(np.any((cx >= clu[:, 1]) & (cx <= clu[:, 1] + clu[:, 3]) & (cy >= clu[:, 2]) & (cy <= clu[:, 2] + clu[:, 4])))
            if best_ind >= 0.5:
                kind = "dup"
            elif best_ind >= 0.3:
                kind = "near"
            elif best_clu >= 0.3 or inside:
                kind = "cluster"
            elif best_ind >= 0.1:
                kind = "weak"
            else:
                kind = "background"
            s[f"fp_{kind}"] += 1
    total = defaultdict(int)
    for video, s in stats.items():
        for k, v in s.items():
            total[k] += v
    stats["TOTAL"] = total
    for video, s in stats.items():
        print(f"\n=== video {video} ===")
        for thr in (0.5, 0.4, 0.3):
            tp, fp, fn = s[f"tp@{thr}"], s[f"fp@{thr}"], s[f"fn@{thr}"]
            f1 = 2 * tp / max(2 * tp + fp + fn, 1)
            print(f" IoU>={thr}: TP {tp} FP {fp} FN {fn} P {tp/max(tp+fp,1):.4f} R {tp/max(tp+fn,1):.4f} F1 {f1:.4f}")
        print(f" tp_csv(check) {s['tp_csv']}")
        print(" GT c0 %d (TP %d) | c2 %d (TP %d)" % (s["gt_c0"], s["tp_c0"], s["gt_c2"], s["tp_c2"]))
        print(" recall by sqrt-area: " + " | ".join(
            f"{b}: {s['tp_'+b]}/{s['gt_'+b]}={s['tp_'+b]/max(s['gt_'+b],1):.3f}" for b in ("lt12", "12-16", "16-22", "ge22")))
        fn = max(s["fn@0.5"], 1)
        print(" FN split: " + " | ".join(f"{k} {s['fn_'+k]} ({s['fn_'+k]/fn:.1%})" for k in ("none", "weak", "near", "dup")))
        print(" FN c2 split: " + " | ".join(f"{k} {s['fn_c2_'+k]}" for k in ("none", "weak", "near", "dup")))
        fp = max(s["fp@0.5"], 1)
        print(" FP split: " + " | ".join(f"{k} {s['fp_'+k]} ({s['fp_'+k]/fp:.1%})" for k in ("dup", "near", "cluster", "weak", "background")))
        if video != "TOTAL":
            for cls in (0, 2):
                v = sizes.get((video, cls))
                if v:
                    q = np.percentile(v, [5, 25, 50, 75, 95])
                    print(f" size c{cls} sqrt-area px p5/25/50/75/95: " + "/".join(f"{x:.1f}" for x in q))
            print(f" conf median TP {np.median(conf_tp[video]):.3f} FP {np.median(conf_fp[video]):.3f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] == "center")
