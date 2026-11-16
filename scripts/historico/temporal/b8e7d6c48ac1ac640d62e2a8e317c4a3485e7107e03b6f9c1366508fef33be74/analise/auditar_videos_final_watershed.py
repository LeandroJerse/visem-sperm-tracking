"""Read-only audit of frozen Watershed results; writes separate analysis artifacts."""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.analise.relatorio_videos_watershed import carregar

BATCH = ROOT / "resultados/videos/watershed/final/batch__20261003T173630992371Z"
OUTPUT = ROOT / "analise/estatisticas_videos_final_watershed.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def frame_key(row):
    return row["video_id"], int(row["quadro"])


def groups(path):
    for key, rows in itertools.groupby(read_csv(path), frame_key):
        yield key, list(rows)


def consume(iterator, pending, key):
    if pending is not None and pending[0] == key:
        return pending[1], next(iterator, None)
    return [], pending


def boxes(rows):
    return np.array([[float(r[f"caixa_{k}_px"]) for k in
                      ("x", "y", "largura", "altura")] for r in rows], dtype=float).reshape(-1, 4)


def iou_matrix(a, d):
    low = np.maximum(a[:, None, :2], d[None, :, :2])
    high = np.minimum(a[:, None, :2] + a[:, None, 2:], d[None, :, :2] + d[None, :, 2:])
    intersection = np.prod(np.maximum(high - low, 0), axis=2)
    return intersection / (np.prod(a[:, 2:], axis=1)[:, None] + np.prod(d[:, 2:], axis=1)[None, :] - intersection)


def maximum_pairs(edges):
    """Independent cardinality check; does not check the sum-IoU tie-break."""
    matches = {}

    def visit(index, seen):
        for other in edges[index]:
            if other in seen:
                continue
            seen.add(other)
            if other not in matches or visit(matches[other], seen):
                matches[other] = index
                return True
        return False

    return sum(visit(index, set()) for index in range(len(edges)))


def exact_f1(rows):
    tp, fp, fn = (sum(int(r[f"{c}_individuos"]) for r in rows) for c in ("tp", "fp", "fn"))
    return Fraction(2 * tp, 2 * tp + fp + fn)


def main():
    print("Validating the existing report loader...", flush=True)
    data = carregar(BATCH)
    manifest = data["manifesto"]
    audit = {}
    for field in ("saidas_sha256", "origens_sha256"):
        total_bytes = 0
        for name, expected in manifest[field].items():
            path = (ROOT / name).resolve(strict=True)
            assert path.is_relative_to(ROOT), name
            assert digest(path) == expected, name
            total_bytes += path.stat().st_size
        audit[field] = {"files": len(manifest[field]), "bytes": total_bytes, "divergences": 0}
        print(field, audit[field], flush=True)
    old_report = BATCH / "relatorios/20261003T180942197862Z"
    report = read_json(old_report / "relatorio.json")
    for name, expected in report["origens_sha256"].items():
        assert digest(ROOT / name) == expected, name
    assert digest(old_report / "relatorio.pdf") == report["pdf_sha256"]
    assert (old_report / "execucao_origem.json").read_bytes() == (BATCH / "execucao.json").read_bytes()
    assert (old_report / "plano_origem.json").read_bytes() == (BATCH / "plano.json").read_bytes()
    audit["original_report"] = {"sources": len(report["origens_sha256"]), "pdf_sha256": report["pdf_sha256"], "pages": report["paginas"]}
    audit["archived_code_files"] = len(manifest["codigo"]["sha256_arquivos"])
    summary = list(read_csv(BATCH / "ranking.csv"))
    per_video = list(read_csv(BATCH / "resumo_por_video.csv"))
    ids = [row["configuracao_id"] for row in summary]
    videos = ["14", "24", "38", "82"]
    paths = {row["configuracao_id"]: ROOT / row["pasta"] for row in manifest["execucoes"]}
    frame_stats, checked, diagnostics = {}, {}, {}
    for ident in ids:
        folder = paths[ident]
        streams = {name: iter(groups(folder / f"{name}.csv")) for name in ("anotacoes", "deteccoes", "pares", "pendentes")}
        pending = {name: next(stream, None) for name, stream in streams.items()}
        counts = Counter()
        times, frame_f1, zero_tp = [], [], Counter()
        error_counts, error_iou, area_ratios = Counter(), [], []
        for frame in read_csv(folder / "por_quadro.csv"):
            key = frame_key(frame)
            parts = {}
            for name, stream in streams.items():
                parts[name], pending[name] = consume(stream, pending[name], key)
            ann, det, pairs, unmatched = (parts[k] for k in ("anotacoes", "deteccoes", "pares", "pendentes"))
            assert len(ann) == int(frame["quantidade_anotacoes"]), (ident, key, "annotations")
            assert len(det) == int(frame["quantidade_deteccoes"]), (ident, key, "detections")
            ai = {int(r["indice_anotacao"]): i for i, r in enumerate(ann)}
            di = {int(r["indice_deteccao"]): i for i, r in enumerate(det)}
            assert len(ai) == len(ann) and len(di) == len(det)
            ab, db = boxes(ann), boxes(det)
            for coords in (ab, db):
                assert np.isfinite(coords).all() and (coords[:, 2:] > 0).all()
                assert (coords[:, :2] >= -1e-8).all()
                assert (coords[:, :2] + coords[:, 2:] <= np.array([640, 480]) + 1e-8).all()
            ac = np.array([int(r["classe"]) for r in ann])
            dc = np.array([int(r["classe"]) for r in det])
            overlaps = iou_matrix(ab, db)
            used_a, used_d, local = set(), set(), Counter()
            for pair in pairs:
                a, d = ai[int(pair["indice_anotacao"])], di[int(pair["indice_deteccao"])]
                assert a not in used_a and d not in used_d
                used_a.add(a); used_d.add(d)
                assert int(pair["classe_anotacao"]) == ac[a] and int(pair["classe_deteccao"]) == dc[d]
                group = "aglomerados" if ac[a] == 1 else "individuos"
                assert (ac[a] == 1) == (dc[d] == 1) and pair["grupo"] == group
                assert overlaps[a, d] >= .5 - 1e-12
                assert math.isclose(overlaps[a, d], float(pair["iou"]), abs_tol=1e-12)
                assert (pair["classe_correta"] == "True") == (ac[a] == dc[d])
                local[f"tp_{group}"] += 1
                local[f"localizadas_classe_{ac[a]}"] += 1
                if group == "individuos":
                    local[f"matriz_{ac[a]}_{dc[d]}"] += 1
            leftover_a, leftover_d = set(), set()
            for row in unmatched:
                is_fn = row["tipo"] == "FN"
                assert row["tipo"] in ("FN", "FP")
                index = (ai if is_fn else di)[int(row["indice"])]
                observed = leftover_a if is_fn else leftover_d
                assert index not in observed and index not in (used_a if is_fn else used_d)
                observed.add(index)
                source = (ann if is_fn else det)[index]
                assert row["classe"] == source["classe"]
                assert np.allclose(boxes([row]), boxes([source]), rtol=0, atol=1e-10)
                group = "aglomerados" if int(row["classe"]) == 1 else "individuos"
                assert row["grupo"] == group
                local[f"{row['tipo'].lower()}_{group}"] += 1
            assert leftover_a == set(range(len(ann))) - used_a
            assert leftover_d == set(range(len(det))) - used_d
            for group, cluster in (("individuos", False), ("aglomerados", True)):
                indices_a = np.flatnonzero((ac == 1) == cluster)
                indices_d = np.flatnonzero((dc == 1) == cluster)
                edges = [np.flatnonzero(overlaps[a, indices_d] >= .5).tolist() for a in indices_a]
                assert maximum_pairs(edges) == local[f"tp_{group}"], (ident, key, "maximum cardinality")
                for count in ("tp", "fp", "fn"):
                    assert local[f"{count}_{group}"] == int(frame[f"{count}_{group}"])
            for cl in (0, 1, 2):
                assert int(np.count_nonzero(ac == cl)) == int(frame[f"anotacoes_classe_{cl}"])
                assert local[f"localizadas_classe_{cl}"] == int(frame[f"localizadas_classe_{cl}"])
            for a, d in itertools.product((0, 2), repeat=2):
                assert local[f"matriz_{a}_{d}"] == int(frame[f"matriz_{a}_{d}"])
            if ident == ids[0]:
                for a in leftover_a:
                    if ac[a] == 1:
                        continue
                    own = (dc != 1) & (overlaps[a] >= .5)
                    other = (dc == 1) & (overlaps[a] >= .5)
                    if own.any():
                        category = "caixa_individual_iou_suficiente_disputa"
                    elif other.any():
                        category = "caixa_aglomerado_iou_suficiente"
                    elif len(det) and overlaps[a].max() > 0:
                        category = "sobreposicao_insuficiente_caixas_emitidas"
                        best = int(overlaps[a].argmax())
                        error_iou.append(float(overlaps[a, best]))
                        area_ratios.append(float(np.prod(db[best, 2:]) / np.prod(ab[a, 2:])))
                    else:
                        category = "sem_sobreposicao_caixas_emitidas"
                    error_counts[category] += 1
            counts.update({name: len(rows) for name, rows in parts.items()})
            counts["frames"] += 1
            times.append(int(frame["tempo_detector_ns"]) / 1e6)
            if frame["f1_individuos"]:
                frame_f1.append(float(frame["f1_individuos"]))
            if int(frame["tp_individuos"]) == 0 and int(frame["fn_individuos"]) > 0:
                zero_tp[key[0]] += 1
        assert all(value is None for value in pending.values()), ident
        checked[ident] = dict(counts)
        frame_stats[ident] = {
            "tempo_ms_media": float(np.mean(times)), "tempo_ms_mediana": float(np.median(times)),
            "tempo_ms_p95": float(np.quantile(times, .95)),
            "f1_quadro_quartis_descritivos": np.quantile(frame_f1, [0, .25, .5, .75, 1]).tolist(),
            "quadros_com_individuos_sem_tp_por_video": dict(zero_tp),
        }
        if ident == ids[0]:
            diagnostics = {"scope": "Only emitted boxes. Rejected candidate geometry was not saved for videos.",
                           "fn_categories": dict(error_counts), "insufficient_iou_quantiles": np.quantile(error_iou, [.25, .5, .75]).tolist(),
                           "box_area_ratio_quantiles": np.quantile(area_ratios, [.25, .5, .75]).tolist(),
                           "smaller_boxes": sum(r < 1 for r in area_ratios)}
            assert sum(error_counts.values()) == int(summary[0]["fn_individuos"])
        print("Reconciled", ident, checked[ident], flush=True)
    sensitivity = []
    for removed in videos:
        scores = {ident: exact_f1([r for r in per_video if r["configuracao_id"] == ident and r["video_id"] != removed]) for ident in ids}
        order = sorted(ids, key=lambda ident: (-scores[ident], ident))
        sensitivity.append({"video_retirado": removed, "ordem": order, "f1": {i: float(scores[i]) for i in ids}})
    images = {r["configuracao_id"]: r for r in read_csv(BATCH / "origens/resumo_configuracoes_selecao.csv")}
    differences = {r["configuracao_id"]: float(r["f1_individuos"]) - float(images[r["configuracao_id"]]["f1_individuos"]) for r in summary}
    output = {
        "date_utc": datetime.now(timezone.utc).isoformat(), "batch": str(BATCH.relative_to(ROOT)).replace('\\', '/'),
        "manifest_sha256": digest(BATCH / "execucao.json"), "audit_script_sha256": digest(Path(__file__)),
        "method": "Existing F1/IoU protocol; descriptive leave-one-video-out sensitivity, no fitting, no significance tests, no confidence intervals, no new selection rule.",
        "pair_audit": "All saved boxes, pairs and unmatched rows reconciled; independent maximum-cardinality check for both groups on every frame. Sum-IoU tie-break was not recomputed.",
        "integrity": audit, "reconciliation": checked, "ranking": summary, "per_video": per_video,
        "frame_descriptives": frame_stats, "sensitivity": sensitivity, "delta_f1_videos_minus_images": differences,
        "leader_fn_diagnostic": diagnostics, "diagnostic_config_id": ids[0],
        "limitations": ["Four videos, temporal dependence, historical exposure to data must be acknowledged.",
                        "No detector rerun or video re-decoding; media checked by hash and recorded decoding evidence.",
                        "Counts are frame occurrences, not unique biological individuals."]
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("RESULT", json.dumps({"sensitivity": sensitivity, "delta": differences, "frames": frame_stats, "diagnostics": diagnostics}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
