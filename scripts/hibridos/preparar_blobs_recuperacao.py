"""Prepare a finite paired grid; optionally verify proposals on the training set."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import numpy as np
from algoritmos.hibridos import blobs_recuperacao as algorithm
from algoritmos.hibridos.features import assign
from algoritmos.hibridos.proposals import overlap
from scripts.hibridos.ciclo_blobs_escalas import INDEX, ROOT, read, preflight, sample_data


def build_conditions(base, reviewed_count=0):
    if type(reviewed_count) is not int or reviewed_count < 0:
        raise ValueError('invalid reviewed-negative count')
    config = {'family': 'blobs', 'schema': algorithm.SCHEMA,
              'base': deepcopy(base), 'recovery': None, 'recovery_threshold': 0.}
    control = {'id': 'control', 'config': config,
               'options': {'features': 'hog', 'kernel': 'linear', 'C': 1.},
               'threshold': 1.5, 'mining': {'rounds': 0, 'per_frame': 20, 'score_min': -1.}}
    conditions = [control]
    for margin in (2., 6., 10.):
        item = deepcopy(control)
        item['id'] = f'recovery_margin{int(margin)}'
        item['config']['recovery'] = {**deepcopy(base), 'polarity': 'dark', 'margin': margin,
                                      'repeatability': 2, 'max_candidates': 192}
        conditions.append(item)
    if reviewed_count:
        for original in list(conditions):
            item = deepcopy(original); item['id'] += '_mining'
            item['mining']['rounds'] = 1; conditions.append(item)
    return conditions


def coverage(boxes, annotations):
    matrix = overlap(boxes, annotations[:, 1:])
    covered = (matrix >= .5).any(axis=0)
    return {str(c): {'annotations': int(np.sum(annotations[:, 0] == c)),
                     'covered': int(np.sum(covered & (annotations[:, 0] == c)))} for c in (0, 1, 2)}


def hash_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--conferir-propostas', action='store_true', help='Training-only bounded verification; no SVM fit or selection.')
    parser.add_argument('--saida-plano', type=Path, default=ROOT/'analise/plano_executavel_blobs_recuperacao.json', help='New plan path for an explicit revision; existing differing plans are never overwritten.')
    args = parser.parse_args()
    index = read(INDEX)
    source = ROOT / index['completed']['5'] / 'resumo.json'
    prior = read(source)
    conditions = build_conditions(prior['selected']['config'], reviewed_count=0)
    train, _, sources = preflight()
    paths = [ROOT / p for p in ('algoritmos/hibridos/blobs_recuperacao.py',
             'scripts/hibridos/treino_blobs_recuperacao.py',
             'scripts/hibridos/selecao_blobs_recuperacao.py',
             'scripts/hibridos/preparar_blobs_recuperacao.py')]
    plan = {'status': 'prepared_not_executed', 'round': None,
            'basis': str(source.relative_to(ROOT)), 'basis_sha256': hash_file(source),
            'conditions': conditions, 'control': 'control',
            'training_frames': len(train), 'groups': sorted({s['group_id'] for s in train}),
            'training_samples': [{k: str(v) if isinstance(v, Path) else v for k, v in s.items()} for s in train],
            'reviewed_negatives': 0,
            'mining_skipped': 'No explicit reviewed negative manifest yet.',
            'proposal_verification_budget': 4*len(train),
            'nested_fit_upper_bound_without_mining': 4*(9*8//2+9),
            'code': {p.relative_to(ROOT).as_posix(): hash_file(p) for p in paths},
            'scope': 'No round directory, full SVM training or video evaluation created.'}
    destination = args.saida_plano.resolve()
    if not destination.is_relative_to(ROOT/'analise'):
        raise ValueError('prepared plans belong under analise')
    original = ROOT/'analise/plano_executavel_blobs_recuperacao.json'
    if destination != original and original.exists():
        plan['supersedes'] = {'path': str(original.relative_to(ROOT)), 'sha256': hash_file(original),
                              'reason': 'Updated selection/training validation and call-local fit reuse; no change to proposal configurations.'}
    if destination.exists() and read(destination) != plan:
        raise ValueError('Prepared plan changed: record a revision before replacing it.')
    destination.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
    if not args.conferir_propostas:
        print(json.dumps({'plan': str(destination), 'conditions': len(conditions)})); return
    target = ROOT / 'analise/verificacao_propostas_blobs_recuperacao.json'
    if target.exists():
        raise FileExistsError('Verification already exists; retain it and define a new attempt explicitly.')
    rows = []
    for item in conditions:
        for sample in train:
            image, annotations = sample_data(sample)
            boxes, detail = algorithm.propose(image, item['config'])
            labels = assign(boxes, annotations)
            rows.append({'condition': item['id'], 'participant': sample['group_id'], 'frame': sample['frame'],
                         'coverage': coverage(boxes, annotations),
                         'unlimited_coverage': coverage(detail['unlimited_boxes'], annotations),
                         'proposals': len(boxes), 'capped': detail['capped'], 'duplicates': detail['duplicates'],
                         'positive_small_proposals': int(np.sum(labels == 2))})
        print('Verified proposals: '+item['id'], flush=True)
    for name, expected in sources.items():
        assert hash_file(name) == expected
    for name, expected in index['code'].items():
        assert hash_file(ROOT / name) == expected, name
    totals = {}
    for item in conditions:
        found = [r for r in rows if r['condition'] == item['id']]
        totals[item['id']] = {'coverage': {str(c): {k: sum(r['coverage'][str(c)][k] for r in found)
                                          for k in ('annotations', 'covered')} for c in (0, 1, 2)},
                              'proposals': sum(r['proposals'] for r in found),
                              'capped': sum(r['capped'] for r in found),
                              'small_positive_participants': sorted({r['participant'] for r in found if r['positive_small_proposals']})}
    output = {'status': 'verified_proposals_only', 'plan': str(destination.relative_to(ROOT)),
              'plan_sha256': hash_file(destination), 'evaluations': len(rows), 'totals': totals, 'rows': rows,
              'svm_trained': False, 'external_evaluated': False, 'old_sources_unchanged': True,
              'note': 'Coverage admits nonexclusive overlaps; it is not detection recall or F1 and does not select a model.'}
    target.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(totals))


if __name__ == '__main__':
    main()
