import unittest
import numpy as np
from scripts.analise.metricas_classe0 import evaluated_row,summarize,metric
from algoritmos.hibridos import blobs_classe0 as module


class ClassZeroTests(unittest.TestCase):
    def test_swaps_are_not_true_positives(self):
        r={'video_id':'11','frame':0,'annotations':[[0,0,0,10,10],[2,30,0,10,10]]}
        row=evaluated_row(r,[[0,0,10,10],[30,0,10,10]],[2,0])
        self.assertEqual([metric(summarize([row]))[k] for k in ('tp','fp','fn')],[0,1,1])

    def test_training_excludes_ambiguous_and_emits_only_zero(self):
        record={'split':'train','group':'11','frame':0,'labels':np.array([0,0,1,2,3,-1]),
                'features':np.repeat(np.array([[3],[4],[-3],[-4],[-5],[100.]]),308,axis=1),
                'boxes':np.array([[i*20,0,10,10] for i in range(6)],float),
                'extra_negatives':np.empty((0,308)), 'review_negatives':np.empty((0,308))}
        model=module.train([record],{'features':'compact','kernel':'linear','C':1}, {'family':'blobs'}, 0,.5,False)
        self.assertEqual(model['counts']['positive0'],2);self.assertEqual(model['counts']['non_target'],3)
        b,l,s=module.predict_record(record,model)
        self.assertTrue(np.all(l==0));self.assertGreater(len(b),0)
        with self.assertRaises(ValueError):module.train([{**record,'split':'validation'}],model['options'],model['config'],0,.5,False)


if __name__=='__main__':unittest.main()
