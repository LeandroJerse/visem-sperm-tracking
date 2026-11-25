"""Tracking over every detector's pipeline track, with the tracker condition chosen on internal validation.

Per system and fold: the six conditions of the 16/11/2026 tracking study run on
the full internal-validation videos (pipeline-track detections); the highest
combined HOTA (IoU similarity) wins, ties keep the lowest condition id. The
winner then runs once on the full test videos. t06 needs scores: its high-score
cut is the median score of the detections kept on internal validation; systems
without scores (classic) use t01..t05. Ground truth: labels_ftid, classes 0/2.
Videos with annotation gaps (only participant 23: frames 823-972 and 1084-1107
lack labels) are tracked per contiguous annotated segment, each with a fresh
tracker, and the segments are combined as independent sequences.
"""
import argparse
import gzip
import json
import os
import statistics
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import numpy as np

from algoritmos.rastreamento.rastreador import Tracker, validate_config
from scripts.analise.avaliacao_rastreamento import clear_and_identity, combine_clear, combine_hota, hota
from scripts.comparacao_justa import dados, estagio2, plano
from scripts.rastreamento.executar import CONDITIONS, CRITERIA

OUTPUT = plano.OUTPUT / 'rastreamento'
MATCHING = 0.5


def segments(frames: list) -> list:
    """Contiguous runs of sorted frame indices."""
    runs = []
    for frame in frames:
        if runs and frame == runs[-1][-1] + 1:
            runs[-1].append(frame)
        else:
            runs.append([frame])
    return runs


def ground_truth(participant: str) -> list:
    """Per annotated frame (sorted): list of (identity, box) for individuals."""
    info = dados.video_info(participant)
    folder = dados.ftid_path(participant)
    frames = []
    for frame in sorted(dados.annotated_frames(participant)):
        rows = [line.split() for line in (folder / f'{participant}_frame_{frame}_with_ftid.txt').read_text(
            encoding='utf-8').splitlines() if line.strip()]
        plain = dados.read_labels(dados.label_path(participant, frame))
        if len(rows) != len(plain):
            raise ValueError(f'identity file differs from labels: {participant}:{frame}')
        items = []
        for row, (label, x, y, w, h) in zip(rows, plain):
            if int(row[1]) != label or any(abs(float(a) - b) > 1e-9 for a, b in zip(row[2:], (x, y, w, h))):
                raise ValueError(f'identity file differs from labels: {participant}:{frame}')
            if label in (0, 2):
                items.append((row[0], [(x - w / 2) * info['width'], (y - h / 2) * info['height'],
                                       w * info['width'], h * info['height']]))
        frames.append(items)
    return frames


def detections(rows: list, participant: str) -> list:
    rows = sorted((r for r in rows if r['participant'] == participant), key=lambda r: r['frame_index'])
    if [r['frame_index'] for r in rows] != sorted(dados.annotated_frames(participant)):
        raise ValueError('detections do not cover every annotated frame: ' + participant)
    output = []
    for row in rows:
        keep = [i for i, label in enumerate(row['labels']) if label in (0, 2)]
        scores = row['scores'] or [1.0] * len(row['labels'])
        output.append(([row['boxes'][i] for i in keep], [scores[i] for i in keep]))
    return output


def track_video(detected: list, truth: list, config: dict, frames: list) -> dict:
    """Track each contiguous annotated segment with a fresh tracker; combine segments as sequences."""
    position = {frame: i for i, frame in enumerate(frames)}
    pieces = {criterion: dict(hota=[], clear=[]) for criterion in CRITERIA}
    for run in segments(frames):
        tracker = Tracker(config)
        tracks = [tracker.update(*detected[position[f]]) for f in run]
        sequence = list(zip([truth[position[f]] for f in run], tracks))
        for criterion, spec in CRITERIA.items():
            pieces[criterion]['hota'].append({k: np.asarray(v) for k, v in hota(sequence, spec)['parts'].items()})
            pieces[criterion]['clear'].append(clear_and_identity(sequence, spec, MATCHING))
    metrics = {}
    for criterion, piece in pieces.items():
        parts = piece['hota'][0] if len(piece['hota']) == 1 else combine_hota(piece['hota'])['parts']
        clear = piece['clear'][0] if len(piece['clear']) == 1 else combine_clear(piece['clear'])
        metrics[criterion] = dict(hota_parts=parts, clear=clear, segments=len(piece['clear']))
    return metrics


def combine(videos: list) -> dict:
    result = {}
    for criterion in CRITERIA:
        combined = combine_hota([v[criterion]['hota_parts'] for v in videos])
        combined.pop('parts')
        result[criterion] = dict(hota=dict(combined),
                                 clear=combine_clear([v[criterion]['clear'] for v in videos]))
    return result


def _plain(value):
    return value.tolist() if hasattr(value, 'tolist') else float(value)


def validation_rows(system: str, fold_number: int) -> list:
    context = estagio2.system_context(system, fold_number)
    chosen = estagio2.read_json(estagio2.SELECTION_DIR / system / f'fold{fold_number}.json')
    setting = chosen['tracks']['pipeline']
    raw = estagio2.load_raw(system, fold_number, setting['k'], context['fold']['validation'], 'all')
    rows = estagio2.rows_for(context, raw, setting['threshold'], setting['alpha'], chosen['reference_size'])
    return rows


def run_one(arguments) -> str:
    system, fold_number = arguments
    target = OUTPUT / system / f'fold{fold_number}.json'
    if target.is_file():
        return 'cached'
    plan = plano.load()
    fold = plan['folds'][fold_number]
    rows = validation_rows(system, fold_number)
    scored = plan['systems'][system]['kind'] != 'classic'
    conditions = {name: dict(config) for name, config in CONDITIONS.items() if scored or name != 't06'}
    high = None
    if scored:
        kept = [s for r in rows for s, label in zip(r['scores'], r['labels']) if label in (0, 2)]
        high = float(statistics.median(kept)) if kept else None
        if high is None:
            conditions.pop('t06')
        else:
            conditions['t06']['high_score'] = high
    conditions = {name: validate_config(config) for name, config in conditions.items()}
    selection = {}
    for name, config in conditions.items():
        videos = [track_video(detections(rows, p), ground_truth(p), config, sorted(dados.annotated_frames(p))) for p in fold['validation']]
        selection[name] = combine(videos)
    scores = {name: m['iou']['hota']['hota'] for name, m in selection.items()}
    winner = min(scores, key=lambda name: (-scores[name], name))
    path = estagio2.TEST_DIR / system / f'fold{fold_number}' / 'predicoes_pipeline.json.gz'
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        test_rows = json.load(stream)
    per_video = {p: track_video(detections(test_rows, p), ground_truth(p), conditions[winner], sorted(dados.annotated_frames(p)))
                 for p in fold['test']}
    test = combine(list(per_video.values()))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(dict(
        system=system, fold=fold_number, plan_sha256=plan['sha256'], t06_high_score=high,
        conditions={n: dict(c) for n, c in conditions.items()},
        validation={n: {c: dict(hota=m[c]['hota'], clear=m[c]['clear']) for c in m} for n, m in selection.items()},
        winner=winner, test=test,
        test_by_participant={p: {c: dict(clear=v[c]['clear'], hota=combine([v])[c]['hota'], hota_parts=v[c]['hota_parts'],
                                         segments=v[c]['segments']) for c in v} for p, v in per_video.items()},
        created_at=datetime.now(timezone.utc).isoformat()), indent=2, default=_plain), encoding='utf-8')
    return f"{winner} HOTA={test['iou']['hota']['hota']:.4f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--systems', default=','.join(plano.load()['systems']))
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    args = parser.parse_args()
    plan = plano.load()
    tasks = [(s, f['fold']) for s in args.systems.split(',') for f in plan['folds']]
    with ProcessPoolExecutor(args.workers) as pool:
        for task, status in zip(tasks, pool.map(run_one, tasks)):
            print('tracking', task, status, flush=True)


if __name__ == '__main__':
    main()
