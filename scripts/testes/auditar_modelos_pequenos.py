"""Verify saved full models through public inference without training."""
import importlib
from pathlib import Path

import cv2
import numpy as np
from threadpoolctl import threadpool_limits

from algoritmos.hibridos.individuos_temporal import predict_record
from scripts.pequenos.registros import build_records
from scripts.pequenos.planos import TRAIN_GROUPS
from scripts.temporais.planos import ROOT, read, save


def main():
    cv2.setNumThreads(4)
    index = read(ROOT / 'resultados/ciclo_pequenos_20261019.json')
    checks = []
    with threadpool_limits(limits=1):
        for key, directory in index['rounds'].items():
            if '_hibrido/round' not in key or key.rsplit('round', 1)[1] not in ('3', '4'):
                continue
            batch = Path(directory)
            plan = read(batch / 'plano.json')
            training = read(batch / 'treinamento.json')
            track = key.split('/')[0]
            base = read(index['plans'][track])
            module = importlib.import_module('algoritmos.hibridos.' + plan['family'])
            for cid, result in training['results'].items():
                model = module.load_model(result['model_path'])
                assert set(model['groups']) == TRAIN_GROUPS
                condition = next(c for c in plan['conditions'] if c['id'] == cid)
                records = build_records(base, index['rounds'][track + '/round0'], condition)
                selected = [next(r for r in records if r['group'] == group) for group in sorted(TRAIN_GROUPS)]
                for record in selected:
                    image = cv2.imdecode(np.fromfile(record['input_path'], np.uint8), cv2.IMREAD_COLOR)
                    assert image is not None
                    actual = module.predict(image, model)
                    expected = predict_record(record, model)
                    for position, (left, right) in enumerate(zip(actual, expected)):
                        if position < 2:
                            np.testing.assert_array_equal(left, right)
                        else:
                            np.testing.assert_allclose(left, right, rtol=1e-12, atol=1e-12)
                    checks.append(dict(track=key, condition=cid, sample=record['id'],
                                       model=result['model_path'], sha256=result['model_sha256'],
                                       detections=len(actual[0]), public_inference_matches_cache=True))
                    print('PUBLIC INFERENCE', key, cid, record['id'], flush=True)
                    save(ROOT / 'analise/verificacao_modelos_pequenos_20261019.json',
                         dict(status='in_progress', scope='first frame per development participant per full model; not OOF equivalence', checks=checks))
    assert checks, 'No trained full models were available'
    save(ROOT / 'analise/verificacao_modelos_pequenos_20261019.json',
         dict(status='complete', scope='first frame per development participant per full model; not OOF equivalence', checks=checks))


if __name__ == '__main__':
    main()
