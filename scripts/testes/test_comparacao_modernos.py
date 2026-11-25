"""Task D contracts: confidence choice, freezes, completeness, reconciliation, benchmark statistics."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.analise import relatorio_comparacao_modernos as rel
from scripts.modernos.torchvision_detection import avaliar as av
from scripts.modernos.torchvision_detection import benchmark as bm


def trial(confidence, f1):
    return dict(confidence=confidence, summary=dict(aggregate=dict(por_grupo=dict(individuos=dict(f1=f1)))))


class ConfidenceTests(unittest.TestCase):
    def test_highest_f1_wins(self):
        self.assertEqual(av.choose_confidence([trial(.1, .5), trial(.3, .7), trial(.5, .6)])['confidence'], .3)

    def test_tie_takes_higher_confidence(self):
        self.assertEqual(av.choose_confidence([trial(.2, .7), trial(.4, .7), trial(.1, .7)])['confidence'], .4)

    def test_undefined_f1_is_zero(self):
        self.assertEqual(av.choose_confidence([trial(.05, None), trial(.7, 0.)])['confidence'], .7)


class DecisionTests(unittest.TestCase):
    def test_highest_selection_f1_is_candidate(self):
        decision = av.decide({'yolo11s': .63, 'faster_rcnn': .70, 'ssdlite_mobilenet': .40})
        self.assertEqual((decision['winner'], decision['promoted']), ('faster_rcnn', True))

    def test_tie_with_control_keeps_control(self):
        decision = av.decide({'yolo11s': .63, 'faster_rcnn': .63, 'ssdlite_mobilenet': .40})
        self.assertEqual((decision['winner'], decision['promoted']), ('yolo11s', False))

    def test_missing_model_is_reported_not_dropped(self):
        decision = av.decide({'yolo11s': .63, 'faster_rcnn': None, 'ssdlite_mobilenet': .40})
        self.assertEqual(decision['not_evaluated'], ['faster_rcnn'])
        self.assertEqual(decision['winner'], 'yolo11s')


class FreezeTests(unittest.TestCase):
    def base(self):
        return dict(phase='selection_images', model='faster_rcnn', confidence=.3, weights_sha256='w',
                    inventory_sha256='i', runtime=dict(a=1), sources={})

    def check(self, freeze, phase='selection'):
        av.verify_freeze(freeze, phase=phase, model='faster_rcnn', weights_sha256='w', inventory_sha256='i',
                         runtime=dict(a=1))

    def test_valid_freeze_passes(self):
        self.check(self.base())

    def test_runtime_contract_matches_its_saved_json_copy(self):
        for model in av.MODELS:
            runtime = av.runtime_contract(model)
            saved = json.loads(json.dumps(dict(self.base(), model=model, runtime=runtime)))
            av.verify_freeze(saved, phase='selection', model=model, weights_sha256='w', inventory_sha256='i',
                             runtime=av.runtime_contract(model))

    def test_wrong_phase_model_weights_or_confidence_is_refused(self):
        for change in (dict(phase='selection'), dict(model='ssdlite_mobilenet'), dict(weights_sha256='x'),
                       dict(confidence=.33), dict(runtime=dict(a=2)), dict(inventory_sha256='z')):
            with self.assertRaises(ValueError):
                self.check(dict(self.base(), **change))

    def test_final_requires_cycle_freeze_listing_this_model(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / 'congelamento_ciclo.json'
            with self.assertRaises(ValueError):
                av.require_cycle_freeze(missing, 'faster_rcnn', 'w')
            av.save(missing, dict(models={'faster_rcnn': dict(weights_sha256='w', confidence=.3)}))
            self.assertEqual(av.require_cycle_freeze(missing, 'faster_rcnn', 'w')['confidence'], .3)
            with self.assertRaises(ValueError):
                av.require_cycle_freeze(missing, 'faster_rcnn', 'changed')


class CompletenessTests(unittest.TestCase):
    def test_missing_or_duplicated_frames_are_rejected(self):
        expected = ['13:0', '13:1']
        av.check_complete([dict(id='13:0'), dict(id='13:1')], expected)
        for rows in ([dict(id='13:0')], [dict(id='13:0'), dict(id='13:0')], [dict(id='13:0'), dict(id='13:2')]):
            with self.assertRaises(ValueError):
                av.check_complete(rows, expected)


def summary(parts):
    groups = {p: dict(por_grupo=dict(individuos=dict(tp=t, fp=f, fn=n))) for p, (t, f, n) in parts.items()}
    total = [sum(v[i] for v in parts.values()) for i in range(3)]
    return dict(aggregate=dict(por_grupo=dict(individuos=dict(tp=total[0], fp=total[1], fn=total[2]))), by_participant=groups)


class ReconciliationTests(unittest.TestCase):
    def test_participants_sum_to_aggregate(self):
        rel.reconcile(summary({'14': (3, 1, 2), '24': (5, 0, 1)}))

    def test_mismatch_is_rejected(self):
        broken = summary({'14': (3, 1, 2), '24': (5, 0, 1)})
        broken['aggregate']['por_grupo']['individuos']['tp'] += 1
        with self.assertRaises(ValueError):
            rel.reconcile(broken)

    def test_macro_f1_is_mean_of_participant_f1(self):
        macro = rel.macro_f1(summary({'14': (1, 1, 0), '24': (0, 0, 2)}))
        self.assertAlmostEqual(macro, (2 / 3 + 0) / 2)

    def test_macro_ignores_participant_without_cases(self):
        self.assertAlmostEqual(rel.macro_f1(summary({'14': (1, 0, 0), '24': (0, 0, 0)})), 1.)

    def test_partial_panel_is_not_a_complete_evaluation(self):
        with self.assertRaises(ValueError):
            rel.require_participants(summary({'14': (1, 0, 0)}), {'14', '24', '38', '82'})


class BenchmarkTests(unittest.TestCase):
    def test_latency_statistics(self):
        stats = bm.latency_statistics([.01] * 19 + [.1], total_seconds=.29)
        self.assertAlmostEqual(stats['median_ms'], 10.)
        self.assertGreater(stats['p95_ms'], 10.)
        self.assertAlmostEqual(stats['throughput_fps_batch1'], 20 / .29)
        self.assertEqual(stats['measurements'], 20)

    def test_protocol_constants(self):
        self.assertEqual((bm.WARMUP, bm.REPETITIONS, bm.BATCH), (10, 3, 1))


if __name__ == '__main__':
    unittest.main()
