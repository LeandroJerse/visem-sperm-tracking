"""Synthetic regression tests; never access the research dataset."""

from dataclasses import replace
import tempfile
from pathlib import Path
import unittest

import cv2
import numpy as np

from algoritmos.classicos.classificacao import ConfiguracaoArea
from algoritmos.classicos.limiarizacao import (
    ConfiguracaoLimiarizacao, ConfiguracaoMorfologia, detectar,
)
from algoritmos.classicos.limiarizacao_hibrida import (
    SegmentationConfig, inspect_image, classify_candidates, FEATURE_NAMES,
)
from algoritmos.classicos.svm_limiarizacao import (
    label_candidates, train_model, save_model, load_model,
)
from scripts.analise.avaliacao_deteccao import Objeto


def base_config():
    off = ConfiguracaoMorfologia('elipse', 3, 0)
    return ConfiguracaoLimiarizacao('manual', 'claro', 100, off, off,
                                  8, 1, None, ConfiguracaoArea(30, 150))


def scene():
    image = np.zeros((80, 100), np.uint8)
    image[10:15, 10:15] = 180
    image[30:40, 40:50] = 200
    return image


class SegmentationTests(unittest.TestCase):
    def test_disabled_extensions_match_original_for_both_polarities(self):
        for polarity in ('claro', 'escuro'):
            image = scene() if polarity == 'claro' else 255 - scene()
            base = replace(base_config(), polaridade=polarity)
            before = image.copy()
            inspection = inspect_image(image, SegmentationConfig(base))
            result = classify_candidates(inspection)
            self.assertEqual(result.deteccoes, detectar(image, base).deteccoes)
            np.testing.assert_array_equal(image, before)
            self.assertEqual(inspection.features.shape, (2, len(FEATURE_NAMES)))
            self.assertTrue(np.isfinite(inspection.features).all())

    def test_rejected_small_candidate_is_preserved_in_diagnostics(self):
        config = SegmentationConfig(replace(base_config(), area_minima=26))
        inspection = inspect_image(scene(), config)
        self.assertEqual(len(inspection.candidates), 2)
        self.assertEqual([c.reason for c in inspection.candidates], ['area_below_minimum', 'accepted'])
        self.assertEqual(len(classify_candidates(inspection).deteccoes), 1)

    def test_adaptive_mask_matches_opencv_and_has_no_scalar_threshold(self):
        image = scene()
        config = SegmentationConfig(base_config(), method='adaptive_gaussian', window_size=15, offset=-4)
        inspection = inspect_image(image, config)
        expected = cv2.adaptiveThreshold(image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 15, -4)
        np.testing.assert_array_equal(inspection.masks['threshold'], expected)
        self.assertIsNone(classify_candidates(inspection).limiar_utilizado)

    def test_background_correction_preserves_polarity_symmetry(self):
        image = scene()
        config = SegmentationConfig(base_config(), background_size=21, gaussian_size=3)
        light = inspect_image(image, config)
        dark = inspect_image(255 - image, replace(config, base=replace(base_config(), polaridade='escuro', limiar_manual=154)))
        np.testing.assert_array_equal(light.masks['final'], dark.masks['final'])

    def test_empty_and_single_pixel_features_are_finite(self):
        image = np.zeros((9, 9), np.uint8)
        self.assertEqual(inspect_image(image, SegmentationConfig(base_config())).features.shape, (0, len(FEATURE_NAMES)))
        image[0, 0] = 255
        self.assertTrue(np.isfinite(inspect_image(image, SegmentationConfig(base_config())).features).all())

    def test_invalid_parameters(self):
        for kwargs in ({'window_size': 4}, {'offset': float('nan')},
                       {'background_size': -1}, {'gaussian_size': True}, {'method': 'magic'}):
            with self.subTest(kwargs=kwargs), self.assertRaises((ValueError, TypeError)):
                SegmentationConfig(base_config(), **kwargs)


class TrainingTests(unittest.TestCase):
    def test_training_labels_ignore_detector_class(self):
        inspection = inspect_image(scene(), SegmentationConfig(base_config()))
        labels = label_candidates(inspection, [Objeto(0, 1, 10, 10, 5, 5), Objeto(1, 2, 40, 30, 10, 10)])
        self.assertEqual([row['label'] for row in labels], [1, 2])

    def test_ambiguous_and_unmatched_candidates_are_not_training_negatives(self):
        inspection = inspect_image(scene(), SegmentationConfig(base_config()))
        rows = label_candidates(inspection, [Objeto(0, 0, 10, 10, 5, 5), Objeto(1, 2, 10, 10, 5, 5)])
        self.assertEqual([r['status'] for r in rows], ['ambiguous', 'unmatched'])
        self.assertTrue(all(r['label'] is None for r in rows))

    @staticmethod
    def training_data():
        rng = np.random.default_rng(42)
        y = np.tile(np.repeat([0, 1, 2], 4), 4)
        x = rng.normal(0, .02, (len(y), len(FEATURE_NAMES))) + y[:, None] * 3
        groups = np.repeat(['a', 'b', 'c', 'd'], 12)
        return x, y, groups

    def test_grouped_training_and_persistence(self):
        x, y, groups = self.training_data()
        model, report = train_model(x, y, groups, 'config-hash', [1.0], [.1], 2, 42)
        for fold in report['folds']:
            self.assertFalse(set(fold['train_groups']) & set(fold['validation_groups']))
        self.assertGreater((model.predict(x, 'config-hash') == y).mean(), .95)
        with self.assertRaises(ValueError):
            model.predict(x, 'another-config')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'model'
            save_model(model, report, path)
            restored = load_model(path)
            np.testing.assert_array_equal(model.predict(x, 'config-hash'), restored.predict(x, 'config-hash'))
            with self.assertRaises(FileExistsError):
                save_model(model, report, path)
            with (path / 'model.joblib').open('ab') as handle:
                handle.write(b'corrupted')
            with self.assertRaises(ValueError):
                load_model(path)

    def test_training_rejects_missing_classes_and_group_count(self):
        x, y, groups = self.training_data()
        with self.assertRaises(ValueError):
            train_model(x[y != 2], y[y != 2], groups[y != 2], 'hash', [1.0], [.1], 2, 42)
        with self.assertRaises(ValueError):
            train_model(x, y, np.repeat('a', len(y)), 'hash', [1.0], [.1], 2, 42)


if __name__ == '__main__':
    unittest.main()
