"""Synthetic contracts for temporal preprocessing, without dataset access."""
import unittest
import cv2
import numpy as np

from algoritmos.temporal.agregacao import aggregate, validate_config, window_indices


def config(k, method='mean', **extra):
    return dict(k=k, method=method, polarity='bright', **extra)


def constant(value, shape=(32, 32, 3)):
    return np.full(shape, value, np.uint8)


class TemporalTests(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(window_indices(10, 30, 4), (9, 10, 11, 12))
        self.assertEqual(window_indices(0, 30, 4), (0, 1, 2, 3))
        self.assertEqual(window_indices(29, 30, 4), (26, 27, 28, 29))
        for args in [(0, 3, 4), (-1, 30, 3), (30, 30, 3), (0, 30, 2), (True, 30, 3)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                window_indices(*args)

    def test_identity_is_exact_and_independent(self):
        image = np.random.default_rng(42).integers(0, 256, (25, 27, 3), dtype=np.uint8)
        for method in ['mean', 'median', 'extreme', 'aligned_mean', 'aligned_median', 'nlm']:
            result, diagnostics = aggregate([image], 0, config(1, method))
            np.testing.assert_array_equal(result, image)
            self.assertFalse(np.shares_memory(result, image))
            self.assertEqual(diagnostics['k'], 1)

    def test_even_mean_and_median(self):
        frames = [constant(v) for v in [0, 10, 20, 30]]
        for method in ['mean', 'median']:
            result, _ = aggregate(frames, 1, config(4, method))
            np.testing.assert_array_equal(result, constant(15))
        for frame, value in zip(frames, [0, 10, 20, 30]):
            np.testing.assert_array_equal(frame, constant(value))

    def test_no_overflow_and_polarity(self):
        result, _ = aggregate([constant(255)] * 3, 1, config(3))
        np.testing.assert_array_equal(result, constant(255))
        frames = [constant(v) for v in [10, 20, 30]]
        for polarity, expected in [('bright', 30), ('dark', 10)]:
            cfg = config(3, 'extreme'); cfg['polarity'] = polarity
            result, _ = aggregate(frames, 1, cfg)
            np.testing.assert_array_equal(result, constant(expected))

    def test_invalid_configuration(self):
        for cfg in [config(4, 'nlm'), config(3, 'unknown'), config(3, flow={'levels': 0}),
                    config(3, nlm={'h': float('nan')}), config(3, nlm={'search_window': 4})]:
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                validate_config(cfg)

    def test_invalid_frames(self):
        for frames, target in [([], 0), ([constant(0)] * 3, 3),
                               ([constant(0).astype(float)] * 3, 1),
                               ([constant(0), constant(0), constant(0, (4, 4, 3))], 1),
                               ([constant(0)] * 4, 1)]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                aggregate(frames, target, config(3))

    def test_aligned_uniform_and_occlusion_fallback(self):
        for method in ['aligned_mean', 'aligned_median']:
            target = constant(80)
            result, diagnostic = aggregate([constant(240), target, constant(0)], 1, config(3, method))
            np.testing.assert_array_equal(result, target)
            self.assertEqual(diagnostic['valid_neighbor_fraction'], [0.0, 0.0])

    def test_aligned_translation_keeps_target_geometry(self):
        rng = np.random.default_rng(17)
        gray = rng.integers(30, 200, (72, 72), dtype=np.uint8)
        target = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        frames = [cv2.warpAffine(target, np.float32([[1, 0, dx], [0, 1, 0]]), (72, 72))
                  for dx in [-2, 0, 2]]
        simple, _ = aggregate(frames, 1, config(3))
        region = np.s_[10:-10, 10:-10]
        error = lambda x: np.abs(x[region].astype(float) - target[region]).mean()
        for method in ['aligned_mean', 'aligned_median']:
            result, diagnostic = aggregate(frames, 1, config(3, method))
            self.assertLess(error(result), error(simple) * .25)
            self.assertGreater(min(diagnostic['valid_neighbor_fraction']), .5)
            self.assertEqual(result.shape, target.shape)

    def test_nlm_target_at_boundary_and_permutation(self):
        frames = [constant(v) for v in [30, 80, 150]]
        for target in [0, 2]:
            result, diagnostic = aggregate(frames, target, config(3, 'nlm'))
            self.assertLessEqual(np.abs(result.astype(int) - frames[target]).max(), 1)
            self.assertEqual(diagnostic['api_order'][1], target)
            self.assertEqual(sorted(diagnostic['api_order']), [0, 1, 2])
        rng = np.random.default_rng(42)
        noisy = [rng.integers(70, 90, (32, 32, 3), dtype=np.uint8) for _ in range(3)]
        first, _ = aggregate(noisy, 1, config(3, 'nlm'))
        second, _ = aggregate([noisy[2], noisy[1], noisy[0]], 1, config(3, 'nlm'))
        self.assertLessEqual(np.abs(first.astype(int)-second.astype(int)).max(), 1)

    def test_supported_grid_is_deterministic_and_preserves_inputs(self):
        for k in [1, 3, 4, 5, 7, 9]:
            frames = [constant(80) for _ in range(k)]
            originals = [frame.copy() for frame in frames]
            for method in ['mean', 'median', 'extreme', 'aligned_mean', 'aligned_median', 'nlm']:
                if method == 'nlm' and k == 4:
                    continue
                for target in sorted({0, k // 2, k - 1}):
                    with self.subTest(k=k, method=method, target=target):
                        cfg = config(k, method)
                        first, diagnostic = aggregate(frames, target, cfg)
                        second, _ = aggregate(frames, target, cfg)
                        np.testing.assert_array_equal(first, second)
                        self.assertEqual(first.dtype, np.uint8)
                        self.assertEqual(first.shape, frames[target].shape)
                        self.assertNotIn('flow', cfg)
                        self.assertIn('flow', diagnostic['config'])
                        for original, frame in zip(originals, frames):
                            np.testing.assert_array_equal(original, frame)


if __name__ == '__main__':
    unittest.main()
