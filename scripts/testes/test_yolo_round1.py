"""Synthetic contracts for the YOLO round1 contrasts; no training or inference."""
import unittest

from algoritmos.modernos.yolo.detector_classes import original_labels
from scripts.modernos.yolo.avaliar_round1 import best_confidence
from scripts.modernos.yolo.round1 import (CONDITIONS, CONTROL, base_config, condition_config,
                                          convert_two_classes, decide)


def trial(confidence, f1):
    return dict(confidence=confidence, summary=dict(aggregate=dict(por_grupo=dict(individuos=dict(f1=f1)))))


class Round1Tests(unittest.TestCase):
    def test_two_class_mapping_drops_clusters_and_keeps_geometry(self):
        rows = [[0, .1, .2, .03, .04], [1, .5, .5, .2, .2], [2, .7, .8, .02, .03]]
        self.assertEqual(convert_two_classes(rows), [[0, .1, .2, .03, .04], [1, .7, .8, .02, .03]])
        self.assertEqual(convert_two_classes([]), [])
        with self.assertRaises(ValueError):
            convert_two_classes([[3, .1, .1, .1, .1]])

    def test_predicted_classes_return_to_original_labels(self):
        self.assertEqual(original_labels([0.0, 1.0, 0.0]), [0, 2, 0])
        with self.assertRaises(KeyError):
            original_labels([2.0])

    def test_each_trained_condition_changes_only_its_declared_factor(self):
        base = base_config()
        self.assertEqual((base['mosaic'], base['scale'], base['imgsz'], base['seed']), (0.0, 0.2, 1024, 42))
        for name, condition in CONDITIONS.items():
            if not condition['trained']:
                with self.assertRaises(ValueError):
                    condition_config(name)
                continue
            config = condition_config(name)
            changed = {k: v for k, v in config.items() if base.get(k) != v}
            self.assertEqual(changed, condition['change'], name)
        self.assertEqual(CONDITIONS['r1c03']['dataset'], 'two_classes')
        self.assertEqual(CONDITIONS['r1c02']['dataset'], 'one_class')

    def test_round_decision(self):
        self.assertEqual(decide({'r1c01': .64, 'r1c02': .70, 'r1c03': .66})['winner'], 'r1c02')
        tie = decide({'r1c01': .64, 'r1c02': .64, 'r1c03': .60})
        self.assertEqual((tie['winner'], tie['promoted']), (CONTROL, False))
        self.assertFalse(decide({'r1c01': .64, 'r1c02': .50, 'r1c03': .63})['promoted'])

    def test_confidence_rule_matches_round0(self):
        self.assertEqual(best_confidence([trial(.1, .6), trial(.2, .7), trial(.3, .7)])['confidence'], .2)
        self.assertEqual(best_confidence([trial(.2, .7), trial(.3, .7), trial(.25, .7)])['confidence'], .25)
        self.assertEqual(best_confidence([trial(.05, None), trial(.7, .1)])['confidence'], .7)


if __name__ == '__main__':
    unittest.main()
