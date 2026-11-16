"""Synthetic contracts for the participant-grouped cross-validation folds."""
import unittest

from scripts.modernos.yolo.validacao_cruzada import FINAL, SELECTION, build_folds

PARTICIPANTS = ['11', '12', '13', '14', '15', '19', '21', '22', '23', '24', '29', '30', '35', '36', '38', '47', '52', '54', '60', '82']


class FoldTests(unittest.TestCase):
    def test_every_participant_is_tested_once_and_never_trained_on(self):
        folds = build_folds(PARTICIPANTS)
        self.assertEqual(len(folds), 5)
        tested = [p for fold in folds for p in fold['test']]
        self.assertEqual(sorted(tested, key=int), sorted(PARTICIPANTS, key=int))
        for fold in folds:
            groups = [set(fold[k]) for k in ('train', 'validation', 'test')]
            self.assertEqual([len(g) for g in groups], [13, 3, 4])
            self.assertFalse(groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
            self.assertEqual(groups[0] | groups[1] | groups[2], set(PARTICIPANTS))

    def test_existing_panels_are_kept_as_folds_and_split_is_deterministic(self):
        folds = build_folds(PARTICIPANTS)
        self.assertEqual(folds[0]['test'], list(SELECTION))
        self.assertEqual(folds[1]['test'], list(FINAL))
        self.assertEqual(folds, build_folds(list(reversed(PARTICIPANTS))))

    def test_wrong_population_is_rejected(self):
        with self.assertRaises(ValueError):
            build_folds(PARTICIPANTS[:-1])


if __name__ == '__main__':
    unittest.main()
