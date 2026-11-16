import unittest
from copy import deepcopy

from scripts.analise.preparar_revisao_erros_blobs import select_cases, validate_answers, validate_rows


class ReviewTests(unittest.TestCase):
    def test_selection_is_deterministic_balanced_and_deduplicated(self):
        candidates = [dict(participant='11', video='11', frame=f, stratum='fp_base',
                           box=[x, 0, 10, 10], model='r5c01', index=x)
                      for f in range(5) for x in (0, 1, 40, 80)]
        result = select_cases(candidates)
        self.assertEqual(result, select_cases(list(reversed(candidates))))
        self.assertEqual(len(result), 8)
        self.assertLessEqual(max(sum(c['frame'] == f for c in result) for f in range(5)), 2)
        for a in result:
            for b in result:
                if a is not b and a['frame'] == b['frame']:
                    self.assertGreaterEqual(abs(a['box'][0]-b['box'][0]), 10)

    def test_validation_rejects_nontraining_and_different_annotations(self):
        row = dict(video_id='11', frame=0, annotations=[[0, 0, 0, 10, 10]],
                   evaluation={'criterios': {'limiar_iou': .5}})
        rows = {'a': [row], 'b': [deepcopy(row)]}
        samples = {('11', 0): dict(split='validation', group_id='11')}
        with self.assertRaises(ValueError): validate_rows(rows, samples)
        samples[('11', 0)]['split'] = 'train'
        validate_rows(rows, samples)
        rows['b'][0]['annotations'][0][0] = 2
        with self.assertRaises(ValueError): validate_rows(rows, samples)

    def test_answers_require_exact_dataset_and_known_options(self):
        manifest = {'dataset_id': 'fixed', 'cases': [{'id': 'e001'}]}
        response = {'version': 1, 'dataset_id': 'fixed', 'reviewer': 'Leandro',
                    'answers': {'e001': {'object': 'individual', 'issue': 'missing_annotation', 'notes': ''}}}
        self.assertEqual(validate_answers(response, manifest), 1)
        bad = deepcopy(response);bad['dataset_id'] = 'other'
        with self.assertRaises(ValueError): validate_answers(bad, manifest)
        bad = deepcopy(response);bad['answers']['e002'] = bad['answers'].pop('e001')
        with self.assertRaises(ValueError): validate_answers(bad, manifest)
        bad = deepcopy(response);bad['answers']['e001']['object'] = 'invented'
        with self.assertRaises(ValueError): validate_answers(bad, manifest)


if __name__ == '__main__': unittest.main()
