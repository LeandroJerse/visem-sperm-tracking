"""Compare saved frozen trajectories with pinned TrackEval; no tracking or inference."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from scripts.rastreamento.executar import INDEX, INVENTORY, ROOT, digest, ground_truth
from scripts.modernos.yolo.dataset import read, save
from scripts.analise.avaliacao_rastreamento import _frames


def require_reference(reference: Path) -> str:
    commit = subprocess.check_output(['git', '-C', str(reference), 'rev-parse', 'HEAD'], text=True).strip()
    if commit != '12c8791b303e0a0b50f753af204249e622d0281a':
        raise ValueError('unexpected TrackEval reference commit')
    status = subprocess.check_output(['git', '-C', str(reference), 'status', '--porcelain', '--untracked-files=all'], text=True)
    if status.strip():
        raise ValueError('TrackEval reference tree is modified')
    return commit


def reference_data(sequence, criterion, box_iou):
    frames, n_gt, n_pred = _frames(sequence, criterion)
    if criterion['kind'] == 'iou':
        for (truth, prediction), (_, _, sim) in zip(sequence, frames):
            a = np.asarray([box for _, box in truth]).reshape(-1, 4)
            b = np.asarray([box for _, box in prediction]).reshape(-1, 4)
            if not np.allclose(sim, box_iou(a, b), atol=1e-12, rtol=1e-12):
                raise ValueError('IoU implementation differs from reference')
    return dict(num_gt_ids=n_gt, num_tracker_ids=n_pred,
                num_gt_dets=sum(len(t) for t, _, _ in frames),
                num_tracker_dets=sum(len(p) for _, p, _ in frames), num_timesteps=len(frames),
                gt_ids=[t for t, _, _ in frames], tracker_ids=[p for _, p, _ in frames],
                similarity_scores=[s for _, _, s in frames])


def main():
    reference = ROOT / 'tmp/TrackEval_reference'
    reference_commit = require_reference(reference)
    sys.path.insert(0, str(reference))
    # Compatibility aliases removed in NumPy 1.24; no reference formula is changed.
    np.float = float
    np.int = int
    from trackeval.metrics import HOTA, CLEAR, Identity
    from trackeval.datasets._base_dataset import _BaseDataset
    hota, clear, identity = HOTA(), CLEAR({'PRINT_CONFIG': False}), Identity({'PRINT_CONFIG': False})
    box_iou = _BaseDataset._calculate_box_ious
    perfect = [[[(1, [0, 0, 10, 10])], [(7, [0, 0, 10, 10])]]] * 3
    data = reference_data(perfect, {'kind': 'iou'}, box_iou)
    assert np.allclose(hota.eval_sequence(data)['HOTA'], 1)
    assert clear.eval_sequence(data)['MOTA'] == 1
    assert identity.eval_sequence(data)['IDF1'] == 1
    split = [(t, [(7 if i < 2 else 8, box) for _, box in p]) for i, (t, p) in enumerate(perfect)]
    data = reference_data(split, {'kind': 'iou'}, box_iou)
    assert np.isclose(identity.eval_sequence(data)['IDF1'], 2 / 3)
    assert clear.eval_sequence(data)['IDSW'] == 1
    index, inventory = read(INDEX), read(INVENTORY)
    report = dict(reference_commit=reference_commit,
                  reference='https://github.com/JonathonLuiten/TrackEval',
                  compatibility='np.float=float and np.int=int aliases, original reference files unchanged',
                  synthetic_checks='perfect tracks and one identity split passed',
                  index_sha256=digest(INDEX), cases={}, combined={})
    for phase, location in index['panels'].items():
        batch = Path(location)
        summary = read(batch / 'resumo.json')
        truths = {v['participant']: ground_truth(v) for v in inventory['videos'] if v['split'] == phase}
        for detector, freeze in index['freezes']['detectors'].items():
            condition = freeze['winner']
            combined = {criterion: {'HOTA': {}, 'CLEAR': {}, 'Identity': {}} for criterion in ('iou', 'centro_10px')}
            for participant, truth in truths.items():
                track_path = batch / detector / f'trajetorias_{condition}__video_{participant}.csv'
                saved = summary['detectors'][detector]['videos'][participant]['conditions'][condition]
                if digest(track_path) != saved['tracks_sha256']:
                    raise ValueError('saved trajectories changed')
                predicted = [[] for _ in truth]
                with track_path.open(encoding='utf-8', newline='') as stream:
                    for row in csv.DictReader(stream, delimiter=';'):
                        predicted[int(row['quadro'])].append((row['identidade'], [float(row[k]) for k in ('x', 'y', 'largura', 'altura')]))
                for criterion, config in [('iou', {'kind': 'iou'}), ('centro_10px', {'kind': 'centre', 'limit': 10})]:
                    data = reference_data(list(zip(truth, predicted)), config, box_iou)
                    h, c, i = hota.eval_sequence(data), clear.eval_sequence(data), identity.eval_sequence(data)
                    expected = saved['metrics'][criterion]
                    actual = dict(hota=float(h['HOTA'].mean()), mota=float(c['MOTA']), idf1=float(i['IDF1']),
                                  tp=int(c['CLR_TP']), fp=int(c['CLR_FP']), fn=int(c['CLR_FN']), id_switches=int(c['IDSW']))
                    historical = dict(hota=expected['hota']['hota'], **{k: expected['clear'][k] for k in actual if k != 'hota'})
                    delta = {k: actual[k] - historical[k] for k in actual}
                    key = '/'.join((phase, detector, condition, participant, criterion))
                    report['cases'][key] = dict(reference=actual, historical=historical, delta=delta,
                                                tracks_sha256=digest(track_path))
                    for name, value in [('HOTA', h), ('CLEAR', c), ('Identity', i)]:
                        combined[criterion][name][participant] = value
                    print(key, delta, flush=True)
            for criterion, values in combined.items():
                h = hota.combine_sequences(values['HOTA'])
                c = clear.combine_sequences(values['CLEAR'])
                i = identity.combine_sequences(values['Identity'])
                report['combined']['/'.join((phase, detector, condition, criterion))] = dict(
                    hota=float(h['HOTA'].mean()), det_a=float(h['DetA'].mean()), ass_a=float(h['AssA'].mean()),
                    mota=float(c['MOTA']), idf1=float(i['IDF1']), id_switches=int(c['IDSW']),
                    tp=int(c['CLR_TP']), fp=int(c['CLR_FP']), fn=int(c['CLR_FN']))
    report['max_absolute_delta'] = {k: max(abs(case['delta'][k]) for case in report['cases'].values())
                                    for k in ('hota', 'mota', 'idf1', 'tp', 'fp', 'fn', 'id_switches')}
    output = ROOT / 'analise/conferencia_trackeval_20261122.json'
    if output.exists():
        raise FileExistsError(output)
    save(output, report)
    print('REPORT', output, report['max_absolute_delta'], flush=True)


if __name__ == '__main__':
    main()
