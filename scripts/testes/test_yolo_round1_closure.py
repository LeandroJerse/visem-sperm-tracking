"""Prevent premature round freezing while training is incomplete."""
import unittest
from scripts.modernos.yolo import fechar_round1 as closure


class ClosureTests(unittest.TestCase):
    def test_media_must_cover_each_expected_video_once(self):
        expected = {'video_13.mp4': 1500, 'video_29.mp4': 1440}
        valid = [dict(path=k, frames=v) for k, v in expected.items()]
        closure.require_media(valid, expected)
        for invalid in [[], valid[:1], valid + valid[:1],
                        [valid[0], dict(path='video_29.mp4', frames=100)]]:
            with self.assertRaises(ValueError):
                closure.require_media(invalid, expected)

    def test_rejects_partial_or_stale_freeze_before_final(self):
        f1 = {'r1c01': .6, 'r1c02': .7, 'r1c03': .5}
        batches = {c: c + '/selection' for c in f1}
        frozen = dict(f1=f1, winner='r1c02', selection_batches=batches)
        closure.require_current_freeze(frozen, f1, batches)
        for bad in [dict(frozen, f1={'r1c01': .6, 'r1c02': .7}),
                    dict(frozen, winner='r1c03'),
                    dict(frozen, selection_batches={**batches, 'r1c02': 'old/selection'})]:
            with self.assertRaises(ValueError):
                closure.require_current_freeze(bad, f1, batches)

    def test_rejects_reusing_panels_for_different_weights(self):
        existing = {'r1c02': {'weights_sha256': 'old', 'panels': {'selection': 'batch'}}}
        with self.assertRaises(ValueError):
            closure.require_same_training(existing, {'r1c02': {'weights_sha256': 'new'}})
        closure.require_same_training(existing, {'r1c02': {'weights_sha256': 'old'}})

    def test_requires_both_training_conditions(self):
        ready = {'r1c02': {'status': 'trained_pending_project_selection'}}
        with self.assertRaises(ValueError):
            closure.require_ready(ready)
        ready['r1c03'] = {'status': 'resuming'}
        with self.assertRaises(ValueError):
            closure.require_ready(ready)
        ready['r1c03']['status'] = 'failed'
        with self.assertRaises(ValueError):
            closure.require_ready(ready)
        ready['r1c03']['status'] = 'trained_pending_project_selection'
        closure.require_ready(ready)


if __name__ == '__main__':
    unittest.main()
