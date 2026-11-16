"""Audit the approved extraction outputs without fitting any estimator."""
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig
from scripts.limiarizacao.hibrido import read_cache


def main():
    directory = Path(__file__).resolve().parent
    root = directory.parents[2]
    outputs = root/'resultados/frame-to-frame/limiarizacao_svm/round0'
    provenance = json.loads((directory/'provenance.json').read_text(encoding='utf-8'))
    for name, expected in provenance['frozen_sha256'].items():
        assert hashlib.sha256((directory/name).read_bytes()).hexdigest() == expected
    for row in provenance['inputs']:
        for key, hash_key in [('imagem', 'sha256_imagem'), ('anotacao', 'sha256_anotacao')]:
            assert hashlib.sha256((root/row[key]).read_bytes()).hexdigest() == row[hash_key]
    result = {'original_input_hashes_verified': 356, 'training_performed': False, 'configurations': {}}
    for name in ('h01', 'h02'):
        config = SegmentationConfig.from_dict(json.loads((directory/f'{name}.json').read_text()))
        x, y, groups, report = read_cache(outputs/name, directory/'manifest.json', config)
        execution = json.loads((outputs/name/'execution.json').read_text())
        assert execution['status'] == 'completed'
        for relative, expected in execution['output_sha256'].items():
            assert hashlib.sha256((outputs/name/relative).read_bytes()).hexdigest() == expected
        assert len(report['sources']) == 133
        assert all(s['split'] == 'train' for s in report['sources'])
        folds = []
        for train, validation in StratifiedGroupKFold(n_splits=2, shuffle=True, random_state=42).split(x, y, groups):
            folds.append({side: {'groups': sorted(set(groups[indices])),
                                'counts': {str(k): int((y[indices] == k).sum()) for k in range(3)}}
                          for side, indices in [('train', train), ('validation', validation)]})
        result['configurations'][name] = {
            'frames': len(report['sources']), 'assignments': report['assignment_counts'],
            'matched_counts': {str(k): int((y == k).sum()) for k in range(3)},
            'matched_by_group_class': report['matched_by_group_class'],
            'groups_with_class': {str(k): sorted(set(groups[y == k])) for k in range(3)},
            'proposed_folds': folds,
            'proposed_folds_valid': all(all(v > 0 for v in side['counts'].values())
                                        for fold in folds for side in fold.values()),
        }
    assert not list(outputs.rglob('*.joblib'))
    target = outputs/'coverage_audit.json'
    with target.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
