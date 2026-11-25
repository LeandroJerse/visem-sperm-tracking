"""Builds the frozen executable plan of the fair comparison (analise/plano_comparacao_justa_20261125.md).

Run once: `python -m scripts.comparacao_justa.plano`. Refuses to overwrite.
"""
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from scripts.comparacao_justa import dados

ROOT = dados.ROOT
PLAN = Path(__file__).resolve().parent / 'plano.json'
OUTPUT = ROOT / 'resultados/comparacao_justa/round0'
SEED = 42
SELECTION, FINAL = ('13', '29', '52', '54'), ('14', '24', '38', '82')
K_CANDIDATES = 8
CONFIDENCE_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70]
MARGIN_GRID = [-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
POSTPROCESSING = {'temporal_k': [1, 3, 7], 'geometry_alpha': [1.0, 0.5, 0.0]}
HALVING = {'rung_epochs': 25, 'survivors': 2, 'max_epochs': 100, 'patience': 20}
LR_FACTORS = [0.1, 0.3, 1.0, 3.0]
AUGMENTATION = {
    'A0': {'fliplr': 0.5, 'flipud': 0.5, 'hsv_v': 0.1, 'scale': 0.2, 'translate': 0.1, 'mosaic': 0.0},
    'A1': {'fliplr': 0.5, 'flipud': 0.5, 'hsv_v': 0.2, 'scale': 0.5, 'translate': 0.2, 'mosaic': 0.0},
}
NETWORKS = {
    'yolo11s': {'optimizer': 'AdamW', 'base_lr': 1e-3, 'imgsz': 1024, 'batch': 4,
                'schedule': 'ultralytics linear, lrf 0.01, warmup 3 epochs', 'pretrained': 'yolo11s.pt (COCO)'},
    'faster_rcnn': {'optimizer': 'SGD momentum 0.9 wd 5e-4', 'base_lr': 5e-3, 'batch': 4,
                    'schedule': 'MultiStep [60, 80] x0.1, linear warmup epoch 0', 'input': 'official min 800 / max 1333',
                    'pretrained': 'COCO_V1 v2'},
    'ssdlite_mobilenet': {'optimizer': 'SGD momentum 0.9 wd 5e-4', 'base_lr': 5e-3, 'batch': 4,
                          'schedule': 'MultiStep [60, 80] x0.1, linear warmup epoch 0', 'input': 'official 320x320',
                          'pretrained': 'COCO_V1'},
}
CLASSIC_FAMILIES = {'limiar_classico': 'limiarizacao', 'blobs_classico': 'blobs', 'watershed_classico': 'watershed'}
HYBRID_REFERENCES = {'limiar_hibrido': 'limiarizacao_hibrido', 'blobs_hibrido': 'blobs_hibrido',
                     'watershed_hibrido': 'watershed_hibrido'}
SVM_OPTIONS = [
    {'features': 'compact', 'kernel': 'linear', 'C': 0.1}, {'features': 'compact', 'kernel': 'linear', 'C': 1.0},
    {'features': 'compact', 'kernel': 'linear', 'C': 10.0}, {'features': 'hog', 'kernel': 'linear', 'C': 0.1},
    {'features': 'hog', 'kernel': 'linear', 'C': 1.0}, {'features': 'hog', 'kernel': 'linear', 'C': 10.0},
    {'features': 'compact', 'kernel': 'rbf', 'C': 1.0}, {'features': 'compact', 'kernel': 'rbf', 'C': 10.0},
]


def build_folds(participants: list) -> list:
    """Identical to scripts/modernos/yolo/validacao_cruzada.build_folds (prepared 16/11/2026, never run)."""
    development = sorted(set(participants) - set(SELECTION) - set(FINAL), key=int)
    if len(set(participants)) != 20 or len(development) != 12:
        raise ValueError('expected twenty participants including the selection and final panels')
    random.Random(SEED).shuffle(development)
    tests = [list(SELECTION), list(FINAL)] + [sorted(development[i:i + 4], key=int) for i in range(0, 12, 4)]
    folds = []
    for number, test in enumerate(tests):
        others = sorted(set(participants) - set(test), key=int)
        random.Random(SEED + 1 + number).shuffle(others)
        folds.append(dict(fold=number, test=test, validation=sorted(others[:3], key=int), train=sorted(others[3:], key=int)))
    return folds


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def canonical(data) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def classic_candidates(family: str) -> list:
    finalists = read(ROOT / f'scripts/{family}/videos/plano_final.json')['configuracoes']
    pool = read(ROOT / f'scripts/{family}/selecao/plano.json')['configuracoes']
    chosen = {c['id'] for c in finalists}
    rest = [c for c in pool if c['id'] not in chosen]
    drawn = random.Random(SEED).sample(rest, K_CANDIDATES - len(finalists))
    entries = [dict(origin='historical finalist', entry=c) for c in finalists]
    entries += [dict(origin='random draw from selection pool, seed 42', entry=c) for c in drawn]
    return [dict(id=f'c{i:02d}', source_id=e['entry']['id'], origin=e['origin'],
                 config={'family': family, 'classic': e['entry']}, sha256=canonical(e['entry']))
            for i, e in enumerate(entries)]


def hybrid_candidates(key: str) -> tuple:
    reference = read(ROOT / 'analise/referencias_temporais_20261018.json')[key]['reference']
    proposal = dict(config=reference['config'], loader=reference['loader'], reference_id=reference['id'])
    candidates = [dict(id=f'c{i:02d}', svm={**option, 'nms': 0.5, 'classify': False})
                  for i, option in enumerate(SVM_OPTIONS)]
    return proposal, candidates


def network_candidates() -> list:
    return [dict(id=f'c{i:02d}', lr_factor=lr, augmentation=aug)
            for i, (aug, lr) in enumerate((a, l) for a in AUGMENTATION for l in LR_FACTORS)]


def build() -> dict:
    participants = dados.participants()
    folds = build_folds(participants)
    systems = {}
    for name, family in CLASSIC_FAMILIES.items():
        systems[name] = dict(kind='classic', family=family, candidates=classic_candidates(family), score='none')
    for name, key in HYBRID_REFERENCES.items():
        proposal, candidates = hybrid_candidates(key)
        systems[name] = dict(kind='hybrid', family=proposal['config']['family'], proposal=proposal,
                             candidates=candidates, score='svm_margin', threshold_grid=MARGIN_GRID,
                             training_target='individuals 0+2 vs annotation-distant background (class 1 negative)')
    for name, recipe in NETWORKS.items():
        systems[name] = dict(kind='network', recipe=recipe, candidates=network_candidates(), score='confidence',
                             threshold_grid=CONFIDENCE_GRID, augmentation=AUGMENTATION, halving=HALVING, amp=True)
    frames = {p: dict(sampled=dados.sampled_frames(p), annotated=len(dados.annotated_frames(p)),
                      frame_count=dados.video_info(p)['frame_count']) for p in participants}
    plan = dict(
        schema='comparacao_justa_v1', round=0, created_at=datetime.now(timezone.utc).isoformat(),
        document='analise/plano_comparacao_justa_20261125.md', approved='pesquisador, 25/11/2026',
        seed=SEED, folds=folds, frames=frames,
        protocol=dict(
            metric='F1 micro de individuos (classes 0+2), IoU >= 0,50, pareamento exclusivo, contagens somadas',
            evaluator='scripts/analise/avaliacao_temporal.evaluate_predictions (avaliacao_individuos v2)',
            sensitivities=['iou_030', 'centro_10px'],
            training_frames='sampled frames (stride 10 + last) of the fold training participants',
            selection_frames='sampled frames of the fold internal-validation participants',
            test_frames='all annotated frames of the fold test participants',
            selection='stage 1: candidate (and epoch) at k1/alpha 1 with its threshold grid; '
                      'stage 2: post-processing (temporal_k x geometry_alpha) and threshold re-chosen for the stage-1 candidate',
            ties='keep simpler/earlier: lower candidate index, earlier epoch, k1 < k3 < k7, alpha 1 < 0.5 < 0, higher threshold',
            tracks={'bruta': 'k1, alpha 1, stage-1 threshold', 'pipeline': 'stage-2 choice'},
            postprocessing=POSTPROCESSING, temporal=dados.temporal_config(7),
            geometry='algoritmos/geometria/calibracao.calibrate; reference size = median of per-participant median '
                     '0/2 box sizes over the fold training participants',
            bootstrap=dict(unit='participant', n=20, replicates=2000, seed=SEED)),
        systems=systems,
        tracking=dict(conditions='t01..t06 of scripts/rastreamento/executar.py', criterion='chosen on internal-validation '
                      'full videos by HOTA; t06 high_score = median score of kept validation detections; '
                      'systems without scores use t01..t05'),
        outputs=str(OUTPUT.relative_to(ROOT)),
    )
    plan['sha256'] = canonical({k: v for k, v in plan.items() if k != 'created_at'})
    return plan


def load() -> dict:
    plan = read(PLAN)
    if canonical({k: v for k, v in plan.items() if k not in ('created_at', 'sha256')}) != plan['sha256']:
        raise ValueError('frozen plan modified')
    return plan


def main():
    if PLAN.exists():
        raise FileExistsError('plan already frozen: ' + str(PLAN))
    plan = build()
    PLAN.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf-8')
    for fold in plan['folds']:
        print(fold)
    print({k: len(v['candidates']) for k, v in plan['systems'].items()}, plan['sha256'])


if __name__ == '__main__':
    main()
