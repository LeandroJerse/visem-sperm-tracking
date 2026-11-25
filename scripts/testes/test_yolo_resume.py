"""Resume contracts without GPU training."""
import unittest
from scripts.modernos.yolo import retomar_round1 as resume


class ResumeTests(unittest.TestCase):
    def test_resume_restores_patience_from_best_checkpoint(self):
        last = dict(epoch=111, optimizer={}, best_fitness=.20171)
        best = dict(epoch=64, best_fitness=.20171)
        self.assertEqual(resume.checkpoint_state(last, best, 300), (112, 65, .20171))

    def test_finished_or_inconsistent_checkpoint_is_rejected(self):
        for last, best in [
            (dict(epoch=-1, optimizer=None), dict(epoch=-1)),
            (dict(epoch=111, optimizer={}, best_fitness=.2), dict(epoch=120, best_fitness=.2)),
            (dict(epoch=111, optimizer={}, best_fitness=.2), dict(epoch=64, best_fitness=.3)),
            (dict(epoch=299, optimizer={}, best_fitness=.2), dict(epoch=64, best_fitness=.2)),
        ]:
            with self.assertRaises(ValueError):
                resume.checkpoint_state(last, best, 300)


if __name__ == '__main__':
    unittest.main()
