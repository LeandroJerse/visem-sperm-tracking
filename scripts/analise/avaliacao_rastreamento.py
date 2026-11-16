"""Multi-object tracking metrics for one sequence: CLEAR MOT, IDF1 and HOTA.

A sequence is a list of frames; each frame is (ground_truth, predicted), both
lists of (identity, [x, y, w, h]). Identities are any hashable values. Only
target individuals must be passed in; there is no ignore region.

CLEAR MOT (Bernardin and Stiefelhagen, 2008) and IDF1 (Ristani et al., 2016)
use a fixed similarity threshold. HOTA (Luiten et al., 2021) follows the
reference algorithm: Hungarian matching weighted by the global alignment score
and averaged over localization thresholds 0.05 ... 0.95.
"""
import numpy as np
from scipy.optimize import linear_sum_assignment

from algoritmos.rastreamento.rastreador import centre_distance, iou_matrix

ALPHAS = np.arange(0.05, 0.99, 0.05)


def similarity(truth: np.ndarray, predicted: np.ndarray, criterion: dict) -> np.ndarray:
    """Similarity in [0, 1]; IoU, or a centre score that is 0.5 at the distance limit."""
    if criterion['kind'] == 'iou':
        return iou_matrix(truth, predicted)
    if criterion['kind'] == 'centre':
        return np.clip(1.0 - centre_distance(truth, predicted) / (2.0 * criterion['limit']), 0.0, 1.0)
    raise ValueError('unknown similarity kind')


def _frames(sequence: list, criterion: dict):
    """Index identities and compute per-frame similarity matrices."""
    truth_ids, predicted_ids, frames = {}, {}, []
    for truth, predicted in sequence:
        t = np.array([truth_ids.setdefault(i, len(truth_ids)) for i, _ in truth], dtype=int)
        p = np.array([predicted_ids.setdefault(i, len(predicted_ids)) for i, _ in predicted], dtype=int)
        if len(set(t.tolist())) != len(t) or len(set(p.tolist())) != len(p):
            raise ValueError('duplicate identity within a frame')
        tb = np.array([b for _, b in truth], dtype=float).reshape(-1, 4)
        pb = np.array([b for _, b in predicted], dtype=float).reshape(-1, 4)
        frames.append((t, p, similarity(tb, pb, criterion) if len(t) and len(p) else np.zeros((len(t), len(p)))))
    return frames, len(truth_ids), len(predicted_ids)


def clear_and_identity(sequence: list, criterion: dict, threshold: float = 0.5) -> dict:
    """MOTA, MOTP, identity switches and IDF1 at one similarity threshold."""
    frames, n_truth, n_predicted = _frames(sequence, criterion)
    tp = fp = fn = switches = 0
    similarity_sum = 0.0
    previous, last_identity = {}, {}
    overlap = np.zeros((n_truth, n_predicted))
    truth_total = predicted_total = 0
    for t, p, sim in frames:
        truth_total += len(t)
        predicted_total += len(p)
        matches = {}
        if len(t) and len(p):
            valid = sim >= threshold
            overlap[t[:, None], p[None, :]] += valid
            # Keep previous correspondences that remain valid, then solve the rest.
            col_of = {int(pid): j for j, pid in enumerate(p)}
            for i, tid in enumerate(t):
                j = col_of.get(previous.get(int(tid)))
                if j is not None and valid[i, j] and j not in matches.values():
                    matches[i] = j
            rows = [i for i in range(len(t)) if i not in matches]
            cols = [j for j in range(len(p)) if j not in matches.values()]
            if rows and cols:
                sub, ok = sim[np.ix_(rows, cols)], valid[np.ix_(rows, cols)]
                r, c = linear_sum_assignment(np.where(ok, min(ok.shape) + 1 + sub, 0.0), maximize=True)
                matches.update({rows[i]: cols[j] for i, j in zip(r, c) if ok[i, j]})
        previous = {}
        for i, j in matches.items():
            tid, pid = int(t[i]), int(p[j])
            if tid in last_identity and last_identity[tid] != pid:
                switches += 1
            last_identity[tid] = pid
            previous[tid] = pid
            similarity_sum += sim[i, j]
        tp += len(matches)
        fn += len(t) - len(matches)
        fp += len(p) - len(matches)
    idtp = 0
    if overlap.size:
        r, c = linear_sum_assignment(overlap, maximize=True)
        idtp = int(overlap[r, c].sum())
    idfn, idfp = truth_total - idtp, predicted_total - idtp
    return dict(tp=tp, fp=fp, fn=fn, id_switches=switches, truth=truth_total, predicted=predicted_total,
                mota=1.0 - (fn + fp + switches) / truth_total if truth_total else None,
                motp=similarity_sum / tp if tp else None,
                precisao=tp / (tp + fp) if tp + fp else None, recall=tp / (tp + fn) if tp + fn else None,
                idtp=idtp, idfp=idfp, idfn=idfn,
                idf1=2 * idtp / (2 * idtp + idfp + idfn) if 2 * idtp + idfp + idfn else None,
                truth_identities=n_truth, predicted_identities=n_predicted)


def hota(sequence: list, criterion: dict) -> dict:
    """HOTA and its DetA / AssA / LocA components, with per-threshold counts for combining."""
    frames, n_truth, n_predicted = _frames(sequence, criterion)
    truth_count, predicted_count = np.zeros(n_truth), np.zeros(n_predicted)
    potential = np.zeros((n_truth, n_predicted))
    for t, p, sim in frames:
        truth_count[t] += 1
        predicted_count[p] += 1
        if len(t) and len(p):
            denominator = sim.sum(0)[None, :] + sim.sum(1)[:, None] - sim
            share = np.divide(sim, denominator, out=np.zeros_like(sim), where=denominator > 0)
            potential[t[:, None], p[None, :]] += share
    alignment = potential / np.maximum(truth_count[:, None] + predicted_count[None, :] - potential, 1e-12)
    tp, fn, fp = (np.zeros(len(ALPHAS)) for _ in range(3))
    localization = np.zeros(len(ALPHAS))
    matched = [np.zeros((n_truth, n_predicted)) for _ in ALPHAS]
    for t, p, sim in frames:
        if not len(t) or not len(p):
            fn += len(t)
            fp += len(p)
            continue
        rows, cols = linear_sum_assignment(alignment[t[:, None], p[None, :]] * sim, maximize=True)
        for a, alpha in enumerate(ALPHAS):
            ok = sim[rows, cols] >= alpha - np.finfo(float).eps
            count = int(ok.sum())
            tp[a] += count
            fn[a] += len(t) - count
            fp[a] += len(p) - count
            localization[a] += sim[rows[ok], cols[ok]].sum()
            matched[a][t[rows[ok]], p[cols[ok]]] += 1
    ass_a, ass_re, ass_pr = (np.zeros(len(ALPHAS)) for _ in range(3))
    for a, counts in enumerate(matched):
        weight = max(tp[a], 1.0)
        ass_a[a] = (counts * counts / np.maximum(truth_count[:, None] + predicted_count[None, :] - counts, 1.0)).sum() / weight
        ass_re[a] = (counts * counts / np.maximum(truth_count[:, None], 1.0)).sum() / weight
        ass_pr[a] = (counts * counts / np.maximum(predicted_count[None, :], 1.0)).sum() / weight
    return combine_hota([dict(tp=tp, fn=fn, fp=fp, ass_a=ass_a, ass_re=ass_re, ass_pr=ass_pr, localization=localization)])


def combine_hota(parts: list) -> dict:
    """Combine sequences as the reference does: sum detections, weight association by TP."""
    tp, fn, fp, localization = (sum(p[k] for p in parts) for k in ('tp', 'fn', 'fp', 'localization'))
    weight = np.maximum(tp, 1.0)
    ass_a, ass_re, ass_pr = (sum(p[k] * p['tp'] for p in parts) / weight for k in ('ass_a', 'ass_re', 'ass_pr'))
    det_a = tp / np.maximum(tp + fn + fp, 1.0)
    hota_alpha = np.sqrt(det_a * ass_a)
    return dict(hota=float(hota_alpha.mean()), det_a=float(det_a.mean()), ass_a=float(ass_a.mean()),
                det_re=float((tp / np.maximum(tp + fn, 1.0)).mean()), det_pr=float((tp / np.maximum(tp + fp, 1.0)).mean()),
                ass_re=float(ass_re.mean()), ass_pr=float(ass_pr.mean()),
                # Reference convention: a threshold without matches contributes LocA = 1.
                loc_a=float((np.maximum(1e-10, localization) / np.maximum(1e-10, tp)).mean()),
                hota_050=float(hota_alpha[np.argmin(np.abs(ALPHAS - 0.5))]),
                parts=dict(tp=tp, fn=fn, fp=fp, ass_a=ass_a, ass_re=ass_re, ass_pr=ass_pr, localization=localization))


def combine_clear(parts: list) -> dict:
    """Sum counts over sequences before computing CLEAR MOT and identity metrics."""
    total = {k: sum(p[k] for p in parts) for k in ('tp', 'fp', 'fn', 'id_switches', 'truth', 'predicted', 'idtp', 'idfp', 'idfn',
                                                    'truth_identities', 'predicted_identities')}
    similarity_sum = sum((p['motp'] or 0.0) * p['tp'] for p in parts)
    total.update(mota=1.0 - (total['fn'] + total['fp'] + total['id_switches']) / total['truth'] if total['truth'] else None,
                 motp=similarity_sum / total['tp'] if total['tp'] else None,
                 precisao=total['tp'] / (total['tp'] + total['fp']) if total['tp'] + total['fp'] else None,
                 recall=total['tp'] / (total['tp'] + total['fn']) if total['tp'] + total['fn'] else None,
                 idf1=2 * total['idtp'] / (2 * total['idtp'] + total['idfp'] + total['idfn'])
                 if 2 * total['idtp'] + total['idfp'] + total['idfn'] else None)
    return total
