import unittest

import numpy as np

from algoritmos.comparacao_justa import hibrido
from scripts.comparacao_justa import avaliacao, estagio1_cpu, estagio2, plano, rastreamento


class PlanTests(unittest.TestCase):
    def test_folds_partition_participants(self):
        plan = plano.load()
        tests = [p for f in plan['folds'] for p in f['test']]
        self.assertEqual(sorted(tests, key=int), sorted(plan['frames'], key=int))
        for fold in plan['folds']:
            groups = [set(fold['train']), set(fold['validation']), set(fold['test'])]
            self.assertEqual(sum(map(len, groups)), 20)
            self.assertFalse(groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])

    def test_equal_candidate_budget(self):
        self.assertEqual({len(s['candidates']) for s in plano.load()['systems'].values()}, {8})

    def test_folds_match_prepared_cross_validation(self):
        self.assertEqual(plano.build_folds(list(plano.load()['frames']))[1]['test'], list(plano.FINAL))


class SelectionTests(unittest.TestCase):
    def test_threshold_tie_keeps_higher(self):
        best = avaliacao.best_threshold([dict(threshold=.2, f1=.5), dict(threshold=.4, f1=.5), dict(threshold=.3, f1=.4)])
        self.assertEqual(best['threshold'], .4)

    def test_candidate_tie_keeps_lower_index(self):
        candidates = [dict(candidate='c03', best=dict(f1=.6)), dict(candidate='c01', best=dict(f1=.6))]
        self.assertEqual(estagio1_cpu.choose(candidates)['candidate'], 'c01')


class FinalizeTests(unittest.TestCase):
    item = dict(boxes=np.array([[10, 10, 30, 30], [12, 12, 30, 30], [100, 100, 10, 10]], np.float32),
                labels=np.array([0, 0, 1], np.int8), scores=np.array([.9, .3, .5], np.float32))

    def test_network_threshold_inclusive(self):
        boxes, _, scores = estagio2.finalize('network', self.item, .5, None, 1.0, [20, 20])
        self.assertEqual(scores, [np.float32(.9), np.float32(.5)])

    def test_hybrid_threshold_then_nms(self):
        boxes, labels, scores = estagio2.finalize('hybrid', self.item, .2, .5, 1.0, [20, 20])
        self.assertEqual(len(boxes), 2)  # overlapping pair suppressed to one, the third kept

    def test_calibration_only_individuals(self):
        item = dict(self.item, scores=None)
        boxes, labels, _ = estagio2.finalize('classic', item, None, None, 0.0, [20, 20])
        self.assertEqual(boxes[0], [15.0, 15.0, 20.0, 20.0])
        self.assertEqual(boxes[2], [100.0, 100.0, 10.0, 10.0])


class HybridTests(unittest.TestCase):
    def test_fit_any_participants_and_negative_clusters(self):
        rng = np.random.default_rng(0)
        records = []
        for group in ('13', '82'):
            for frame in range(3):
                labels = np.array([0] * 5 + [1] * 2 + [3] * 30 + [-1] * 3)
                features = rng.normal(size=(len(labels), 308)).astype(np.float32)
                features[labels == 0, :20] += 3
                records.append(dict(features=features, labels=labels, group=group, frame=frame))
        model = hibrido.fit(records, {'features': 'compact', 'kernel': 'linear', 'C': 1.0, 'nms': .5})
        self.assertEqual(model['groups'], ['13', '82'])
        self.assertEqual(model['counts']['cluster_negative'], 12)
        margin = hibrido.scores(dict(features=records[0]['features'], boxes=np.zeros((40, 4))), model)
        self.assertGreater(margin[:5].mean(), margin[7:37].mean())


class TrackingGapTests(unittest.TestCase):
    config = rastreamento.validate_config(dict(rastreamento.CONDITIONS['t03']))

    @staticmethod
    def video(frames):
        truth = [[('1', [10.0 + i, 10.0, 8.0, 8.0])] for i in range(len(frames))]
        detected = [([[10.0 + i, 10.0, 8.0, 8.0]], [1.0]) for i in range(len(frames))]
        return detected, truth

    def test_segments(self):
        self.assertEqual(rastreamento.segments([0, 1, 2, 5, 6, 9]), [[0, 1, 2], [5, 6], [9]])

    def test_contiguous_video_is_one_sequence(self):
        detected, truth = self.video(range(6))
        metrics = rastreamento.track_video(detected, truth, self.config, list(range(6)))
        self.assertEqual(metrics['iou']['segments'], 1)
        self.assertEqual(metrics['iou']['clear']['tp'], 6)

    def test_gap_splits_and_sums_counts(self):
        frames = [0, 1, 2, 10, 11]
        detected, truth = self.video(frames)
        metrics = rastreamento.track_video(detected, truth, self.config, frames)
        self.assertEqual(metrics['iou']['segments'], 2)
        self.assertEqual(metrics['iou']['clear']['tp'], 5)
        self.assertEqual(metrics['iou']['clear']['truth'], 5)


if __name__ == '__main__':
    unittest.main()
