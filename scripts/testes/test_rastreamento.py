"""Synthetic contracts for the tracker and the tracking metrics; no dataset access."""
import unittest

from algoritmos.rastreamento.rastreador import Tracker, validate_config
from scripts.analise.avaliacao_rastreamento import clear_and_identity, combine_clear, combine_hota, hota

IOU = dict(kind='iou')
CENTRE = dict(kind='centre', limit=10.0)


def box(x, y=100.0, size=20.0):
    return [float(x), float(y), size, size]


def config(**changes):
    base = dict(association='iou', threshold=0.3, motion='none', max_age=1, min_hits=1, high_score=None)
    return {**base, **changes}


def run(tracker, frames):
    return [tracker.update([b for b, _ in frame], [s for _, s in frame]) for frame in frames]


class MetricTests(unittest.TestCase):
    def test_perfect_tracking(self):
        sequence = [([('a', box(10 + t)), ('b', box(300 - t))], [(1, box(10 + t)), (2, box(300 - t))]) for t in range(20)]
        clear, h = clear_and_identity(sequence, IOU), hota(sequence, IOU)
        self.assertEqual((clear['mota'], clear['idf1'], clear['id_switches']), (1.0, 1.0, 0))
        for key in ('hota', 'det_a', 'ass_a', 'loc_a'):
            self.assertAlmostEqual(h[key], 1.0)

    def test_identity_switch_halves_association(self):
        n = 10
        sequence = [([('a', box(10))], [(1 if t < n else 2, box(10))]) for t in range(2 * n)]
        clear, h = clear_and_identity(sequence, IOU), hota(sequence, IOU)
        self.assertEqual(clear['id_switches'], 1)
        self.assertAlmostEqual(clear['mota'], 1 - 1 / (2 * n))
        self.assertAlmostEqual(clear['idf1'], 0.5)
        self.assertAlmostEqual(h['det_a'], 1.0)
        self.assertAlmostEqual(h['ass_a'], 0.5)
        self.assertAlmostEqual(h['hota'], 0.5 ** 0.5)

    def test_missing_half_of_the_detections(self):
        n = 10
        sequence = [([('a', box(10))], [(1, box(10))] if t < n else []) for t in range(2 * n)]
        clear, h = clear_and_identity(sequence, IOU), hota(sequence, IOU)
        self.assertAlmostEqual(clear['mota'], 0.5)
        self.assertAlmostEqual(clear['idf1'], 2 * n / (2 * n + n))
        self.assertAlmostEqual(h['det_a'], 0.5)
        self.assertAlmostEqual(h['ass_a'], 0.5)
        self.assertAlmostEqual(h['hota'], 0.5)

    def test_false_positive_track_and_empty_frames(self):
        sequence = [([('a', box(10))], [(1, box(10)), (9, box(400))]) for _ in range(10)] + [([], []), ([], [(9, box(400))])]
        clear, h = clear_and_identity(sequence, IOU), hota(sequence, IOU)
        self.assertEqual((clear['tp'], clear['fp'], clear['fn']), (10, 11, 0))
        self.assertAlmostEqual(clear['mota'], 1 - 11 / 10)
        self.assertAlmostEqual(h['det_a'], 10 / 21)
        self.assertAlmostEqual(h['ass_a'], 1.0)

    def test_localization_threshold_and_centre_criterion(self):
        # Same centre, larger box: IoU 400/900 = 0.44 fails at 0.5 but the centre criterion matches.
        sequence = [([('a', box(100))], [(1, [95.0, 95.0, 30.0, 30.0])]) for _ in range(5)]
        self.assertEqual(clear_and_identity(sequence, IOU)['tp'], 0)
        self.assertEqual(clear_and_identity(sequence, CENTRE)['tp'], 5)
        h = hota(sequence, IOU)
        self.assertAlmostEqual(h['loc_a'], (8 * 400 / 900 + 11) / 19)  # thresholds without matches count as 1
        self.assertAlmostEqual(h['det_a'], 8 / 19)  # thresholds 0.05 ... 0.40 accept the pair
        far = [([('a', box(100))], [(1, box(111))]) for _ in range(5)]
        self.assertEqual(clear_and_identity(far, CENTRE)['tp'], 0)

    def test_combination_sums_counts(self):
        good = [([('a', box(10))], [(1, box(10))]) for _ in range(10)]
        bad = [([('a', box(10))], []) for _ in range(10)]
        clear = combine_clear([clear_and_identity(good, IOU), clear_and_identity(bad, IOU)])
        self.assertAlmostEqual(clear['mota'], 0.5)
        self.assertAlmostEqual(clear['idf1'], 2 * 10 / (2 * 10 + 10))
        combined = combine_hota([hota(good, IOU)['parts'], hota(bad, IOU)['parts']])
        self.assertAlmostEqual(combined['det_a'], 0.5)
        self.assertAlmostEqual(combined['ass_a'], 1.0)

    def test_duplicate_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            hota([([('a', box(1)), ('a', box(50))], [])], IOU)


class TrackerTests(unittest.TestCase):
    def test_keeps_identity_of_a_moving_object(self):
        frames = [[(box(10 + 3 * t), 0.9), (box(300 - 3 * t, 200), 0.9)] for t in range(15)]
        for motion in ('none', 'kalman'):
            output = run(Tracker(config(motion=motion)), frames)
            self.assertEqual({tuple(i for i, _ in frame) for frame in output}, {(1, 2)}, motion)

    def test_new_identity_after_memory_expires_and_reuse_within_memory(self):
        frames = [[(box(10), 0.9)]] * 3 + [[]] * 3 + [[(box(10), 0.9)]] * 3
        short = [i for frame in run(Tracker(config(max_age=1)), frames) for i, _ in frame]
        self.assertEqual(short, [1, 1, 1, 2, 2, 2])
        long = [i for frame in run(Tracker(config(max_age=5)), frames) for i, _ in frame]
        self.assertEqual(long, [1] * 6)

    def test_confirmation_delay(self):
        frames = [[(box(10), 0.9)]] * 5
        self.assertEqual([len(f) for f in run(Tracker(config(min_hits=3)), frames)], [0, 0, 1, 1, 1])

    def test_kalman_bridges_a_missed_frame_that_plain_iou_loses(self):
        frames = [[(box(10 + 8 * t), 0.9)] if t != 5 else [] for t in range(9)]
        plain = [i for frame in run(Tracker(config(motion='none', max_age=2)), frames) for i, _ in frame]
        kalman = [i for frame in run(Tracker(config(motion='kalman', max_age=2)), frames) for i, _ in frame]
        self.assertEqual(sorted(set(plain)), [1, 2])
        self.assertEqual(set(kalman), {1})

    def test_centre_association_ignores_box_size(self):
        frames = [[([100.0, 100.0, 20.0, 20.0], 0.9)], [([85.0, 85.0, 50.0, 50.0], 0.9)]]
        self.assertEqual([i for f in run(Tracker(config()), frames) for i, _ in f], [1, 2])
        centre = config(association='centre', threshold=10.0)
        self.assertEqual([i for f in run(Tracker(centre), frames) for i, _ in f], [1, 1])

    def test_byte_low_scores_extend_but_never_start_tracks(self):
        byte = config(high_score=0.5)
        frames = [[(box(10), 0.9)], [(box(10), 0.3)], [(box(10), 0.9)], [(box(400), 0.3)]]
        output = run(Tracker(byte), frames)
        self.assertEqual([[i for i, _ in f] for f in output], [[1], [1], [1], []])

    def test_invalid_inputs(self):
        for bad in (config(association='x'), config(threshold=0), config(threshold=1.0), config(motion='x'),
                    config(max_age=0), config(min_hits=0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_config(bad)
        tracker = Tracker(config())
        with self.assertRaises(ValueError):
            tracker.update([box(1)], [])
        with self.assertRaises(ValueError):
            tracker.update([[1.0, 1.0, 0.0, 5.0]], [0.9])
        self.assertEqual(tracker.update([], []), [])


if __name__ == '__main__':
    unittest.main()
