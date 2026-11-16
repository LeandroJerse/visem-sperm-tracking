"""Localization/classification contract and baseline-preserving combination."""
import unittest
import numpy as np
from algoritmos.hibridos.blobs_preservacao import combine,validate
from scripts.analise.avaliacao_individuos import avaliar,Objeto


class PreservationTests(unittest.TestCase):
    def test_swapped_individuals_localize_but_misclassify(self):
        anns=[Objeto(0,0,0,0,10,10),Objeto(1,2,30,0,10,10)]
        pred=[Objeto(0,2,0,0,10,10),Objeto(1,0,30,0,10,10)]
        result=avaliar(anns,pred)
        self.assertEqual(result['por_grupo']['individuos']['tp'],2)
        self.assertEqual(result['por_grupo']['individuos']['fp'],0)
        self.assertEqual(result['por_grupo']['individuos']['fn'],0)
        self.assertEqual(result['classificacao_individuos']['pares_incorretos'],2)
        self.assertEqual(result['classificacao_individuos']['matriz_confusao'],[[0,1],[1,0]])

    def test_base_preserved_even_against_high_score_duplicate(self):
        base=(np.array([[0,0,10,10]],float),np.array([0]),np.array([2.]))
        extra=(np.array([[0,0,10,10],[30,0,10,10],[60,0,10,10]],float),np.array([2,2,1]),np.array([9.,3.,4.]))
        boxes,labels,scores=combine(base,extra)
        np.testing.assert_array_equal(boxes,[[0,0,10,10],[30,0,10,10]])
        self.assertEqual(labels.tolist(),[0,2]);self.assertEqual(scores.tolist(),[2,3])
        np.testing.assert_array_equal(base[0],[[0,0,10,10]])

    def test_empty(self):
        empty=(np.empty((0,4)),np.empty(0,int),np.empty(0))
        self.assertEqual(combine(empty,empty)[0].shape,(0,4))

    def test_mixed_groups_rejected(self):
        model={'config':{'strategy':'preserve'},'groups':['11'],'base':{'groups':['11']},'recovery':{'groups':['12']}}
        with self.assertRaises(ValueError):validate(model)
