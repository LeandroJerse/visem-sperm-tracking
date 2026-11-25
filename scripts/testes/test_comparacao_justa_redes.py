"""Network training of the fair comparison: augmentation, test guard, halving, patience, selection, resume bookkeeping.

Synthetic data only (the plan is read for fold membership). Run with `.venv-yolo`:
  .venv-yolo/Scripts/python.exe -m unittest scripts.testes.test_comparacao_justa_redes
"""
import random
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.comparacao_justa import plano, redes
from scripts.comparacao_justa import treino_torchvision as tv


def epoch_record(epoch: int, f1: float, confidence: float = .3) -> dict:
    return dict(epoch=epoch, best_of_grid=dict(f1=f1, confidence=confidence, tp=1, fp=1, fn=1, precision=.5, recall=.5),
                validation=dict(seconds=1.), epoch_seconds=2., train=dict(seconds=1.))


def history(values: list) -> list:
    return [epoch_record(i + 1, f) for i, f in enumerate(values)]


class AugmentationTests(unittest.TestCase):
    def image_with_box(self, box):
        image = np.zeros((480, 640, 3), np.uint8)
        x1, y1, x2, y2 = box
        image[y1:y2, x1:x2] = 255
        return image

    @staticmethod
    def bright_box(image):
        ys, xs = np.nonzero(image[..., 0] > 200)
        return np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], float)

    def test_identity_keeps_image_and_boxes(self):
        image = self.image_with_box((100, 100, 140, 130))
        out, boxes = tv.random_affine(image, np.array([[100, 100, 140, 130.]]), 1.0, 0., 0.)
        np.testing.assert_array_equal(out, image)
        np.testing.assert_allclose(boxes, [[100, 100, 140, 130]])

    def test_affine_box_follows_pixels(self):
        box = (300, 200, 340, 236)
        out, boxes = tv.random_affine(self.image_with_box(box), np.array([box], float), 1.4, .08, -.05)
        self.assertEqual(len(boxes), 1)
        np.testing.assert_allclose(boxes[0], self.bright_box(out), atol=2.)
        self.assertTrue((out[0, 0] == 114).all() or out[0, 0].sum() == 0)

    def test_affine_matrix_matches_ultralytics(self):
        from ultralytics.data.augment import RandomPerspective
        for seed in range(5):
            transform = RandomPerspective(degrees=0., translate=.2, scale=.5, shear=0., perspective=0.)
            transform.size = (640, 480)
            random.seed(seed)
            _, matrix, scale = transform.affine_transform(np.zeros((480, 640, 3), np.uint8), (0, 0))
            # Recover the draws: matrix = T @ R @ C, so matrix[0, 2] = Tx - scale * 320.
            tx = (matrix[0, 2] + scale * 320) / 640 - .5
            ty = (matrix[1, 2] + scale * 240) / 480 - .5
            self.assertLessEqual(abs(tx), .2 + 1e-6)
            np.testing.assert_allclose(tv.affine_matrix(640, 480, scale, tx, ty), matrix, atol=1e-3)

    def test_box_candidates_match_ultralytics(self):
        from ultralytics.data.augment import RandomPerspective
        rng = np.random.default_rng(1)
        before = np.sort(rng.uniform(0, 100, (50, 4)).reshape(50, 2, 2), axis=1).transpose(0, 2, 1).reshape(50, 4)
        before = before[:, [0, 2, 1, 3]]
        after = before * rng.uniform(.0, 1.2, (50, 1))
        expected = RandomPerspective.box_candidates(before.T, after.T)
        np.testing.assert_array_equal(tv.box_candidates(before, after), expected)

    def test_box_leaving_the_frame_is_dropped(self):
        box = np.array([[600, 440, 630, 470.]])
        _, boxes = tv.random_affine(self.image_with_box((600, 440, 630, 470)), box, 1.0, .2, .2)
        self.assertEqual(len(boxes), 0)

    def test_partially_clipped_box_kept_with_rule(self):
        box = np.array([[600, 100, 640, 130.]])
        _, boxes = tv.random_affine(self.image_with_box((600, 100, 640, 130)), box, 1.0, .05, 0.)
        self.assertEqual(len(boxes), 1)
        self.assertEqual(boxes[0, 2], 640.)

    def test_flips(self):
        box = (100, 50, 140, 90)
        image = self.image_with_box(box)
        flipped, boxes = tv.flip_vertical(image, np.array([box], float))
        np.testing.assert_allclose(boxes[0], self.bright_box(flipped))
        flipped, boxes = tv.flip_horizontal(image, np.array([box], float))
        np.testing.assert_allclose(boxes[0], self.bright_box(flipped))

    def test_value_gain_matches_ultralytics(self):
        from ultralytics.data.augment import RandomHSV
        image = np.random.default_rng(0).integers(0, 256, (48, 64, 3), dtype=np.uint8)
        np.random.seed(7)
        gain = (np.random.uniform(-1, 1, 3) * [0., 0., .2])[2]
        np.random.seed(7)
        labels = RandomHSV(hgain=0., sgain=0., vgain=.2)(dict(img=image.copy()))
        np.testing.assert_array_equal(tv.value_gain(image, gain), labels['img'])

    def test_draw_ranges_and_determinism(self):
        params = dict(fliplr=.5, flipud=.5, hsv_v=.2, scale=.5, translate=.2, mosaic=0.)
        first = [tv.draw(params, np.random.default_rng([42, 3, i])) for i in range(200)]
        again = [tv.draw(params, np.random.default_rng([42, 3, i])) for i in range(200)]
        self.assertEqual(first, again)
        self.assertTrue(all(.5 <= d['scale'] <= 1.5 and abs(d['tx']) <= .2 and abs(d['gain']) <= .2 for d in first))
        self.assertTrue(30 < sum(d['fliplr'] for d in first) < 170)

    def test_mosaic_refused(self):
        with self.assertRaises(ValueError):
            tv.augment(np.zeros((8, 8, 3), np.uint8), np.zeros((0, 4)), dict(fliplr=0, flipud=0, hsv_v=0, scale=0,
                                                                              translate=0, mosaic=.5), np.random.default_rng(0))

    def test_epoch_sampler(self):
        sampler = tv.EpochSampler(10, 42)
        sampler.set_epoch(3)
        first = list(sampler)
        self.assertEqual(sorted(i for _, i in first), list(range(10)))
        self.assertTrue(all(e == 3 for e, _ in first))
        self.assertEqual(first, list(sampler))
        sampler.set_epoch(4)
        self.assertNotEqual([i for _, i in first], [i for _, i in sampler])

    def test_candidates_share_augmentation_semantics(self):
        plan = plano.load()
        for system in redes.SYSTEMS:
            settings = [redes.candidate_settings(plan['systems'][system], c) for c in plan['systems'][system]['candidates']]
            self.assertEqual(len(settings), 8)
            self.assertEqual([s['augmentation'] for s in settings],
                             [redes.candidate_settings(plan['systems']['yolo11s'], c)['augmentation']
                              for c in plan['systems']['yolo11s']['candidates']])
        self.assertAlmostEqual(redes.candidate_settings(plan['systems']['faster_rcnn'], plan['systems']['faster_rcnn']['candidates'][3])['lr'],
                               5e-3 * 3)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.plan = plano.load()

    def test_items_never_include_test(self):
        for fold in self.plan['folds']:
            for split in ('train', 'validation'):
                participants = {p for p, _ in redes.fold_items(self.plan, fold, split)}
                self.assertEqual(participants, set(fold[split]))
                self.assertFalse(participants & set(fold['test']))

    def test_test_split_and_participants_refused(self):
        fold = self.plan['folds'][1]
        with self.assertRaises(PermissionError):
            redes.fold_participants(fold, 'test')
        with self.assertRaises(PermissionError):
            redes.FrameReader(fold)(fold['test'][0], 0)
        with self.assertRaises(PermissionError):
            redes.annotations(fold, fold['test'][0], 0)
        with self.assertRaises(PermissionError):
            redes.individual_boxes(fold, fold['test'][0], 0)
        with self.assertRaises(PermissionError):
            tv.TrainingDataset(fold, [(fold['test'][0], 0)], [[]], {}, 42)

    def test_yolo_pool_refuses_test(self):
        from scripts.comparacao_justa import treino_yolo
        fold = self.plan['folds'][2]
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(PermissionError):
            treino_yolo.ensure_pool(Path(directory), fold, [(fold['train'][0], 0), (fold['test'][0], 0)])

    def test_frame_reader_pickles_without_arrays(self):
        import pickle
        reader = redes.FrameReader(self.plan['folds'][0])
        reader._arrays['x'] = np.zeros(3)
        self.assertEqual(pickle.loads(pickle.dumps(reader))._arrays, {})


class HalvingTests(unittest.TestCase):
    def test_rank_uses_epochs_up_to_rung_and_ties_lower_index(self):
        histories = {'c00': history([.1, .5, .2]), 'c01': history([.5, .1, .9]), 'c02': history([.2, .4, .6])}
        ranking = redes.rank_candidates(histories, ['c00', 'c01', 'c02'], rung_epochs=2)
        self.assertEqual([r['id'] for r in ranking], ['c00', 'c01', 'c02'])
        self.assertEqual(ranking[0]['rung_best'], dict(epoch=2, f1=.5, confidence=.3))
        self.assertEqual(ranking[1]['rung_best']['epoch'], 1)

    def test_incomplete_rung_refused(self):
        with self.assertRaises(ValueError):
            redes.rank_candidates({'c00': history([.1])}, ['c00'], rung_epochs=2)

    def test_best_until_keeps_earliest_tie(self):
        self.assertEqual(redes.best_until(history([.3, .3, .2]), 3)['epoch'], 1)


class PatienceTests(unittest.TestCase):
    budget = redes.Budget(rung_epochs=25, survivors=2, max_epochs=100, patience=20)

    def state(self, done: int, best_epoch: int) -> dict:
        return dict(epochs_done=done, best=dict(epoch=best_epoch, f1=.5), history=[])

    def test_phase1_runs_to_the_rung_without_patience(self):
        self.assertIsNone(redes.stop_reason(self.state(24, 1), self.budget, 1))
        self.assertEqual(redes.stop_reason(self.state(25, 1), self.budget, 1), 'rung')

    def test_patience_counted_across_the_rung(self):
        self.assertEqual(redes.stop_reason(self.state(25, 5), self.budget, 2), 'patience')
        self.assertIsNone(redes.stop_reason(self.state(25, 6), self.budget, 2))
        self.assertEqual(redes.stop_reason(self.state(46, 26), self.budget, 2), 'patience')
        self.assertIsNone(redes.stop_reason(self.state(45, 26), self.budget, 2))

    def test_maximum(self):
        self.assertEqual(redes.stop_reason(self.state(100, 99), self.budget, 2), 'max_epochs')

    def test_register_strict_improvement(self):
        state = redes.new_state()
        self.assertTrue(redes.register_epoch(state, epoch_record(1, .4)))
        self.assertFalse(redes.register_epoch(state, epoch_record(2, .4)))
        self.assertTrue(redes.register_epoch(state, epoch_record(3, .41)))
        self.assertEqual(state['best']['epoch'], 3)
        with self.assertRaises(ValueError):
            redes.register_epoch(state, epoch_record(5, .9))


class SelectionTests(unittest.TestCase):
    def test_final_tie_lower_index_then_epoch(self):
        bests = {'c02': dict(f1=.6, epoch=10), 'c05': dict(f1=.6, epoch=3), 'c07': dict(f1=.59, epoch=1)}
        order = [f'c{i:02d}' for i in range(8)]
        self.assertEqual(redes.choose_final(bests, ['c05', 'c02'], order), 'c02')
        self.assertEqual(redes.choose_final(bests, ['c05', 'c07'], order), 'c05')

    def test_confidence_tie_takes_higher(self):
        from scripts.modernos.torchvision_detection.treinar import grid_best
        best = grid_best([dict(confidence=.2, f1=.5), dict(confidence=.4, f1=.5), dict(confidence=.3, f1=None)])
        self.assertEqual(best['confidence'], .4)


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        plan = plano.load()
        self.ctx = redes.make_context('faster_rcnn', 0, plan, redes.Budget.smoke(), 0, None, base=self.base, smoke=True)
        self.settings = self.ctx.candidates()[0]

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def test_resume_kinds_are_recorded(self):
        record = redes.CandidateRecord(self.ctx, self.settings)
        record.begin(1, redes.new_state())
        self.assertEqual(record.data['resumes'], [])
        state = redes.state_from_history(history([.1]))
        record.fail(RuntimeError('crash'))
        record.begin(1, state)
        self.assertEqual(record.data['resumes'][-1]['kind'], 'interrupted_run')
        record.finish('rung_reached', 'rung', state)
        record = redes.CandidateRecord(self.ctx, self.settings)
        record.begin(2, state)
        self.assertEqual(record.data['resumes'][-1]['kind'], 'continuation_after_rung')
        self.assertEqual(record.data['failures'][0]['kind'], 'RuntimeError')

    def test_restart_after_crash_before_first_checkpoint_is_recorded(self):
        record = redes.CandidateRecord(self.ctx, self.settings)
        record.begin(1, redes.new_state())
        record.fail(RuntimeError('crash'))
        record.begin(1, redes.new_state())
        self.assertEqual(record.data['resumes'][-1]['kind'], 'restart_before_first_checkpoint')

    def test_best_transaction(self):
        directory = self.base / 'w'
        write = lambda path: Path(path).write_bytes(b'weights-1')
        state = redes.state_from_history(history([.2]))
        redes.stage_best(directory, write, 1)
        # Crash after staging, before the state was saved: the staged epoch is unknown to the state -> dropped.
        self.assertEqual(redes.reconcile_best(directory, redes.new_state()), 'dropped_staged')
        self.assertFalse((directory / 'best.pt').exists())
        # Crash after the state was saved, before commit: committed on resume.
        redes.stage_best(directory, write, 1)
        self.assertEqual(redes.reconcile_best(directory, state), 'committed_staged')
        self.assertEqual(redes.read_json(directory / 'best.json')['epoch'], 1)
        self.assertEqual(redes.reconcile_best(directory, state), 'none')
        with self.assertRaises(ValueError):
            redes.reconcile_best(directory, redes.state_from_history(history([.1, .3])))

    def test_history_rebuilds_state(self):
        state = redes.state_from_history(history([.2, .5, .5, .1]))
        self.assertEqual((state['epochs_done'], state['best']['epoch']), (4, 2))

    def test_no_silent_restart_torchvision(self):
        record = redes.CandidateRecord(self.ctx, self.settings)
        record.write_history(redes.state_from_history(history([.2])))
        with self.assertRaises(ValueError):
            tv.run_candidate(self.ctx, self.settings, 1, record)

    def test_no_silent_restart_yolo(self):
        from scripts.comparacao_justa import treino_yolo
        ctx = redes.make_context('yolo11s', 0, plano.load(), redes.Budget.smoke(), 0, None, base=self.base, smoke=True)
        settings = ctx.candidates()[0]
        record = redes.CandidateRecord(ctx, settings)
        record.write_history(redes.state_from_history(history([.2])))
        with self.assertRaises(ValueError):
            treino_yolo.run_candidate(ctx, settings, 2, record)

    def test_finished_fold_is_skipped(self):
        redes.save_json(self.ctx.results / 'selecao.json', dict(plan_sha256=self.ctx.plan['sha256'], chosen=dict(candidate='c00')))
        self.assertEqual(redes.run_fold(self.ctx, trainer=None)['chosen']['candidate'], 'c00')
        redes.save_json(self.ctx.results / 'selecao.json', dict(plan_sha256='other', chosen=dict(candidate='c00')))
        with self.assertRaises(ValueError):
            redes.run_fold(self.ctx, trainer=None)


if __name__ == '__main__':
    unittest.main()
