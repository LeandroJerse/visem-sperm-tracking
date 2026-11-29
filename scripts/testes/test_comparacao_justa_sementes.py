"""Seed-variance diagnostic: the seed reaches the trainers, and the main runs (no 'seed' key) are unchanged.

Run with `.venv-yolo`:
  .venv-yolo/Scripts/python.exe -m unittest scripts.testes.test_comparacao_justa_sementes
"""
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts.comparacao_justa import plano, redes, sementes
from scripts.comparacao_justa import treino_torchvision as tv
from scripts.comparacao_justa import treino_yolo as ty


def settings(system: str, seed=None) -> dict:
    spec = plano.load()['systems'][system]
    entry = redes.candidate_settings(spec, spec['candidates'][3])
    return entry if seed is None else dict(entry, seed=seed)


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.plan = plano.load()

    def ctx(self, system: str):
        return SimpleNamespace(plan=self.plan, system=system, number=1, spec=self.plan['systems'][system],
                               budget=redes.Budget.from_plan(self.plan['systems'][system]['halving']),
                               cache={'data_yaml': Path('data.yaml')}, workers=2, models=Path('m'))

    def test_torchvision_identity_of_main_runs_is_unchanged(self):
        ctx = self.ctx('faster_rcnn')
        entry = settings('faster_rcnn')
        self.assertEqual(tv.identity(ctx, entry), dict(plan_sha256=self.plan['sha256'], system='faster_rcnn', fold=1,
                                                       candidate=entry['id'], lr=entry['lr'],
                                                       augmentation=entry['augmentation_id']))
        self.assertEqual(tv.seed_of(entry), 42)

    def test_torchvision_seed_reaches_identity_and_sampler(self):
        ctx = self.ctx('ssdlite_mobilenet')
        entry = settings('ssdlite_mobilenet', 43)
        self.assertEqual(tv.identity(ctx, entry)['seed'], 43)
        self.assertEqual(tv.seed_of(entry), 43)
        self.assertNotEqual(list(tv.EpochSampler(50, 42)), list(tv.EpochSampler(50, 43)))

    def test_yolo_config_seed(self):
        ctx = self.ctx('yolo11s')
        main = ty.config(ctx, settings('yolo11s'))
        varied = ty.config(ctx, settings('yolo11s', 44))
        self.assertEqual(main['seed'], 42)
        self.assertEqual(varied['seed'], 44)
        self.assertEqual({k: v for k, v in main.items() if k != 'seed'}, {k: v for k, v in varied.items() if k != 'seed'})

    def test_seed_outputs_are_separate_from_the_main_fold(self):
        models, results = sementes.seed_names('faster_rcnn', 43)
        self.assertEqual(models.name, 'fold1_semente43')
        self.assertEqual(results.name, 'fold1_semente43')
        self.assertNotEqual(results, redes.RESULTS / 'faster_rcnn' / 'fold1')
        self.assertIn('fold1_semente43', str(sementes.raw_path('faster_rcnn', 43, '14')))

    def test_seed_42_is_refused(self):
        with self.assertRaises(ValueError):
            sementes.train_one('ssdlite_mobilenet', 42, 0, 1, wait=False)


if __name__ == '__main__':
    unittest.main()
