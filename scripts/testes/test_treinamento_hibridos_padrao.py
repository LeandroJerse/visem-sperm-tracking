"""Guard against external-panel selection and serialization metric drift."""
import unittest
import numpy as np
from algoritmos.hibridos.treinamento import select_model, evaluated_row, summarize


class TrainingTests(unittest.TestCase):
    def test_external_samples_rejected_before_fitting(self):
        for split in ('validation','test'):
            with self.assertRaisesRegex(ValueError,'training records only'):
                select_model([{'split':split}],None,{},[],[])

    def test_wrong_individual_subclass_is_localized_but_misclassified(self):
        row=evaluated_row({'video_id':'12','frame':0,'annotations':np.array([[2,0,0,10,10]])},np.array([[0,0,10,10]]),np.array([0]))
        result=summarize([row])['aggregate']
        self.assertEqual(result['por_grupo']['individuos']['f1'],1.)
        self.assertEqual(result['classificacao_individuos']['acuracia_condicional'],0.)

    def test_empty_predictions_keep_missed_annotations(self):
        row=evaluated_row({'video_id':'12','frame':0,'annotations':np.array([[0,0,0,10,10]])},np.empty((0,4)),np.empty(0,int))
        result=summarize([row])['aggregate']['por_grupo']['individuos']
        self.assertEqual(result['fn'],1)
        self.assertEqual(result['f1'],0.)


if __name__=='__main__':unittest.main()
