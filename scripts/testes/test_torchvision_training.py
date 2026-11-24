"""Task C contracts: checkpoint criterion, stopping, budget and full-state resume (CPU, tiny model)."""
import json
import tempfile
import unittest
from pathlib import Path

import torch

from scripts.modernos.torchvision_detection import treinar as tr


def trial(confidence, f1):
    return dict(confidence=confidence, f1=f1, tp=1, fp=1, fn=1)


class CriterionTests(unittest.TestCase):
    def test_internal_criterion_is_max_f1_of_grid_tie_takes_higher_confidence(self):
        best = tr.grid_best([trial(.05, .4), trial(.3, .6), trial(.5, .6), trial(.7, .1)])
        self.assertEqual((best['confidence'], best['f1']), (.5, .6))

    def test_undefined_f1_counts_as_zero(self):
        self.assertEqual(tr.grid_best([trial(.05, None), trial(.1, None)])['f1'], 0.)

    def test_strict_improvement_updates_best(self):
        state = tr.initial_state()
        state = tr.register_epoch(state, 0, .5)
        state = tr.register_epoch(state, 1, .6)
        self.assertEqual((state['best_epoch'], state['best_f1'], state['epochs_without_improvement']), (1, .6, 0))

    def test_tie_keeps_previous_epoch_and_counts_patience(self):
        state = tr.register_epoch(tr.register_epoch(tr.initial_state(), 0, .5), 1, .5)
        self.assertEqual((state['best_epoch'], state['epochs_without_improvement']), (0, 1))


class StopTests(unittest.TestCase):
    recipe = dict(epochs=100, patience=20, budget_seconds=12 * 3600)

    def test_patience_stops(self):
        state = dict(tr.initial_state(), next_epoch=31, epochs_without_improvement=20, elapsed_seconds=10)
        self.assertEqual(tr.stop_reason(state, self.recipe), 'early_stopping_patience')

    def test_epoch_limit_stops(self):
        self.assertEqual(tr.stop_reason(dict(tr.initial_state(), next_epoch=100), self.recipe), 'max_epochs')

    def test_budget_stops_before_an_epoch_that_would_exceed_it(self):
        state = dict(tr.initial_state(), next_epoch=50, elapsed_seconds=12 * 3600 - 100, last_epoch_seconds=200)
        self.assertEqual(tr.stop_reason(state, self.recipe), 'gpu_time_budget')

    def test_running_state_does_not_stop(self):
        state = dict(tr.initial_state(), next_epoch=5, elapsed_seconds=100, last_epoch_seconds=20)
        self.assertIsNone(tr.stop_reason(state, self.recipe))


class ScheduleTests(unittest.TestCase):
    def test_learning_rate_steps_at_planned_epochs(self):
        model = torch.nn.Linear(2, 1)
        optimizer, scheduler = tr.optimizer_and_scheduler(model, dict(lr=.005, momentum=.9, weight_decay=.0005,
                                                                      milestones=[60, 80], gamma=.1))
        rates = []
        for _ in range(85):
            rates.append(optimizer.param_groups[0]['lr'])
            scheduler.step()
        self.assertAlmostEqual(rates[59], .005)
        self.assertAlmostEqual(rates[60], .0005)
        self.assertAlmostEqual(rates[80], .00005)

    def test_frozen_parameters_are_not_optimized(self):
        model = torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.Linear(2, 1))
        model[0].weight.requires_grad_(False)
        optimizer, _ = tr.optimizer_and_scheduler(model, dict(lr=.1, momentum=.9, weight_decay=0, milestones=[1], gamma=.1))
        self.assertEqual(sum(p.numel() for g in optimizer.param_groups for p in g['params']), 2 + 2 + 1)

    def test_epoch_seed_is_deterministic_and_distinct(self):
        self.assertEqual(tr.epoch_seed(42, 3), tr.epoch_seed(42, 3))
        self.assertNotEqual(tr.epoch_seed(42, 3), tr.epoch_seed(42, 4))


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / 'last.pt'
        self.model = torch.nn.Linear(2, 1)
        self.optimizer, self.scheduler = tr.optimizer_and_scheduler(
            self.model, dict(lr=.1, momentum=.9, weight_decay=0, milestones=[2], gamma=.1))

    def tearDown(self):
        self.folder.cleanup()

    def step(self):
        self.model(torch.ones(1, 2)).sum().backward()
        self.optimizer.step()
        self.optimizer.zero_grad()
        self.scheduler.step()

    def test_full_state_round_trip_keeps_patience_optimizer_and_scheduler(self):
        for _ in range(3):
            self.step()
        state = dict(tr.initial_state(), next_epoch=3, best_epoch=1, best_f1=.4, epochs_without_improvement=2,
                     elapsed_seconds=33.)
        tr.save_checkpoint(self.path, self.model, self.optimizer, self.scheduler, state, plan_sha256='abc')
        model = torch.nn.Linear(2, 1)
        optimizer, scheduler = tr.optimizer_and_scheduler(model, dict(lr=.1, momentum=.9, weight_decay=0, milestones=[2], gamma=.1))
        restored = tr.load_checkpoint(self.path, model, optimizer, scheduler, plan_sha256='abc')
        self.assertEqual(restored['epochs_without_improvement'], 2)
        self.assertEqual(restored['next_epoch'], 3)
        self.assertEqual(scheduler.last_epoch, self.scheduler.last_epoch)
        self.assertAlmostEqual(optimizer.param_groups[0]['lr'], self.optimizer.param_groups[0]['lr'])
        self.assertTrue(torch.equal(model.weight, self.model.weight))
        momentum = optimizer.state[optimizer.param_groups[0]['params'][0]]['momentum_buffer']
        self.assertIsNotNone(momentum)

    def test_resume_refuses_changed_plan(self):
        tr.save_checkpoint(self.path, self.model, self.optimizer, self.scheduler, tr.initial_state(), plan_sha256='abc')
        with self.assertRaises(ValueError):
            tr.load_checkpoint(self.path, self.model, self.optimizer, self.scheduler, plan_sha256='other')

    def test_resume_refuses_weights_only_file(self):
        torch.save(dict(model=self.model.state_dict()), self.path)
        with self.assertRaises(ValueError):
            tr.load_checkpoint(self.path, self.model, self.optimizer, self.scheduler, plan_sha256='abc')


class GridEvaluationTests(unittest.TestCase):
    def rows(self):
        rows = []
        for i in range(6):
            rows.append(dict(id=f'11:{i}', participant='11', frame_index=i,
                             annotations=[[0, 10. + i, 10., 20., 20.], [2, 100., 50., 15., 15.], [1, 300., 300., 40., 40.]],
                             boxes=[[11. + i, 10., 20., 20.], [101., 52., 15., 15.], [400., 400., 10., 10.]],
                             labels=[0, 0, 0], scores=[.9, .3, .06], label_semantics='individual_only'))
        return rows

    def test_parallel_grid_equals_serial_grid(self):
        grid = [.05, .1, .15, .2, .25, .3, .4, .5, .6, .7]
        self.assertEqual(tr.grid_trials(self.rows(), grid, workers=1), tr.grid_trials(self.rows(), grid, workers=4))


class PlanTests(unittest.TestCase):
    def test_materialized_plan_has_both_models_and_fixed_recipe(self):
        plan = json.loads(tr.PLAN.read_text(encoding='utf-8'))
        self.assertEqual(set(plan['models']), {'faster_rcnn', 'ssdlite_mobilenet'})
        recipe = plan['recipe']
        self.assertEqual((recipe['epochs'], recipe['batch_size'], recipe['seed'], recipe['patience']), (100, 4, 42, 20))
        self.assertEqual(recipe['budget_seconds'], 12 * 3600)
        self.assertEqual(recipe['grid'], [.05, .1, .15, .2, .25, .3, .4, .5, .6, .7])
        self.assertEqual(recipe['augmentation'], dict(horizontal_flip=.5))
        self.assertLessEqual(recipe['smoke_steps'], 20)

    def test_smoke_refuses_more_than_twenty_steps(self):
        with self.assertRaises(ValueError):
            tr.check_smoke_steps(21)


if __name__ == '__main__':
    unittest.main()
