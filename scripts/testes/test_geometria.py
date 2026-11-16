"""Synthetic contracts for box-size calibration and sensitivity diagnostics."""
import random
import unittest

from algoritmos.geometria.calibracao import calibrate, validate_config
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.sensibilidade_individuos import CRITERIA, count_matches, evaluate_sensitivity
from scripts.geometria.executar import CONTROL, calibrated_rows, decide


def config(alpha, reference=(20.0, 20.0), image=(640, 480)):
    return dict(alpha=alpha, reference_size=list(reference), image_size=list(image))


def condition(alpha, f1, small):
    return dict(alpha=alpha, summary=dict(aggregate=dict(
        por_grupo=dict(individuos=dict(f1=f1)), cobertura_por_classe={'2': dict(localizadas=small)})))


class CalibrationTests(unittest.TestCase):
    def test_control_is_identity(self):
        boxes = [[10.5, 20.25, 31.0, 17.5], [-3.0, 470.0, 12.0, 30.0]]
        self.assertEqual(calibrate(boxes, config(1.0)), boxes)

    def test_fixed_size_preserves_centre(self):
        (x, y, w, h), = calibrate([[100.0, 200.0, 30.0, 10.0]], config(0.0, reference=(20.0, 18.0)))
        self.assertEqual((w, h), (20.0, 18.0))
        self.assertAlmostEqual(x + w / 2, 115.0)
        self.assertAlmostEqual(y + h / 2, 205.0)

    def test_half_shrinkage(self):
        (_, _, w, h), = calibrate([[100.0, 200.0, 30.0, 10.0]], config(0.5))
        self.assertEqual((w, h), (25.0, 15.0))

    def test_clips_to_image(self):
        (x, y, w, h), = calibrate([[0.0, 470.0, 10.0, 10.0]], config(0.0))
        self.assertEqual((x, y), (0.0, 465.0))
        self.assertEqual((w, h), (15.0, 15.0))

    def test_empty_and_invalid(self):
        self.assertEqual(calibrate([], config(0.0)), [])
        for boxes in ([[1.0, 2.0, 3.0]], [[1.0, 2.0, 0.0, 4.0]], [[float('nan'), 2.0, 3.0, 4.0]], [[700.0, 2.0, 3.0, 4.0]]):
            with self.subTest(boxes=boxes), self.assertRaises(ValueError):
                calibrate(boxes, config(0.0))
        for bad in (config(1.5), config(-0.1), config(0.5, reference=(0.0, 20.0)), config(0.5, image=(0, 480))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_config(bad)

    def test_only_individual_detections_change(self):
        plan = dict(reference=dict(reference_size=[20.0, 20.0]), image_size=[640, 480])
        row = dict(id='1:0', participant='1', annotations=[], boxes=[[100, 100, 40, 40], [200, 200, 60, 60]],
                   labels=[0, 1], scores=[0.9, 0.8])
        result, = calibrated_rows([row], 0.0, plan)
        self.assertEqual(result['boxes'], [[110.0, 110.0, 20.0, 20.0], [200.0, 200.0, 60.0, 60.0]])
        self.assertEqual((result['labels'], result['scores']), ([0, 1], [0.9, 0.8]))
        self.assertEqual(row['boxes'], [[100, 100, 40, 40], [200, 200, 60, 60]])


class SensitivityTests(unittest.TestCase):
    def test_iou_and_centre_thresholds(self):
        truth = [[100.0, 100.0, 20.0, 20.0]]
        larger = [[95.0, 95.0, 30.0, 30.0]]  # same centre, IoU 400/900 = 0.44
        self.assertEqual(count_matches(truth, larger, dict(kind='iou', threshold=0.5)), 0)
        self.assertEqual(count_matches(truth, larger, CRITERIA['iou_030']), 1)
        self.assertEqual(count_matches(truth, larger, CRITERIA['centro_10px']), 1)
        far = [[111.0, 100.0, 20.0, 20.0]]  # centre 11 px away
        self.assertEqual(count_matches(truth, far, CRITERIA['centro_10px']), 0)
        self.assertEqual(count_matches(truth, [[110.0, 100.0, 20.0, 20.0]], CRITERIA['centro_10px']), 1)

    def test_exclusive_and_maximum_cardinality(self):
        truth = [[0.0, 0.0, 20.0, 20.0], [12.0, 0.0, 20.0, 20.0]]
        self.assertEqual(count_matches(truth, [[6.0, 0.0, 20.0, 20.0]], CRITERIA['iou_030']), 1)
        predicted = [[6.0, 0.0, 20.0, 20.0], [16.0, 0.0, 20.0, 20.0]]
        self.assertEqual(count_matches(truth, predicted, CRITERIA['iou_030']), 2)
        self.assertEqual(count_matches([], predicted, CRITERIA['iou_030']), 0)
        self.assertEqual(count_matches(truth, [], CRITERIA['centro_10px']), 0)

    def test_clusters_excluded_and_counts_summed_before_metrics(self):
        rows = [dict(id='1:0', participant='1', annotations=[[0, 100, 100, 20, 20], [1, 300, 300, 80, 80]],
                     boxes=[[95, 95, 30, 30], [300, 300, 80, 80]], labels=[0, 1]),
                dict(id='2:0', participant='2', annotations=[[2, 10, 10, 20, 20], [0, 200, 200, 20, 20]],
                     boxes=[[400, 400, 20, 20]], labels=[0])]
        result = evaluate_sensitivity(rows)['iou_030']
        self.assertEqual({k: result['aggregate'][k] for k in ('tp', 'fp', 'fn')}, dict(tp=1, fp=1, fn=2))
        self.assertAlmostEqual(result['aggregate']['f1'], 2 / 5)
        self.assertEqual(result['by_participant']['1']['f1'], 1.0)
        self.assertEqual(result['by_participant']['2']['f1'], 0.0)
        with self.assertRaises(ValueError):
            evaluate_sensitivity([])

    def test_matches_primary_evaluator_at_iou_050(self):
        rng = random.Random(42)
        rows = []
        for frame in range(40):
            truth = [[rng.choice((0, 2)), rng.uniform(0, 600), rng.uniform(0, 440), rng.uniform(14, 30), rng.uniform(14, 30)]
                     for _ in range(rng.randint(0, 12))]
            boxes = [[a[1] + rng.uniform(-6, 6), a[2] + rng.uniform(-6, 6), a[3] * rng.uniform(0.7, 1.4), a[4] * rng.uniform(0.7, 1.4)]
                     for a in truth if rng.random() < 0.8]
            boxes += [[rng.uniform(0, 600), rng.uniform(0, 440), 20.0, 20.0] for _ in range(rng.randint(0, 3))]
            rows.append(dict(id=f'1:{frame}', participant='1', annotations=truth, boxes=boxes, labels=[0] * len(boxes),
                             label_semantics='individual_only'))
        primary = evaluate_predictions(rows, {r['id']: r['annotations'] for r in rows})['aggregate']['por_grupo']['individuos']
        same = evaluate_sensitivity(rows, {'iou_050': dict(kind='iou', threshold=0.5)})['iou_050']['aggregate']
        self.assertEqual({k: same[k] for k in ('tp', 'fp', 'fn')}, {k: primary[k] for k in ('tp', 'fp', 'fn')})
        self.assertGreater(primary['tp'], 0)


class DecisionTests(unittest.TestCase):
    def test_promotes_highest_eligible(self):
        result = decide({'a100': condition(1.0, 0.60, 5), 'a050': condition(0.5, 0.70, 5), 'a000': condition(0.0, 0.75, 6)})
        self.assertEqual((result['winner'], result['promoted']), ('a000', True))

    def test_tie_with_control_keeps_control(self):
        result = decide({'a100': condition(1.0, 0.60, 5), 'a050': condition(0.5, 0.60, 9), 'a000': condition(0.0, 0.59, 9)})
        self.assertEqual((result['winner'], result['promoted']), (CONTROL, False))

    def test_fewer_small_blocks_promotion(self):
        result = decide({'a100': condition(1.0, 0.60, 5), 'a050': condition(0.5, 0.65, 5), 'a000': condition(0.0, 0.80, 4)})
        self.assertEqual(result['winner'], 'a050')

    def test_tie_between_candidates_keeps_larger_alpha(self):
        result = decide({'a100': condition(1.0, 0.60, 5), 'a050': condition(0.5, 0.70, 5), 'a000': condition(0.0, 0.70, 5)})
        self.assertEqual(result['winner'], 'a050')


if __name__ == '__main__':
    unittest.main()
