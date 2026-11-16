import unittest
import numpy as np
from algoritmos.hibridos.treino_pequenos import fit_filter

class TrainingTests(unittest.TestCase):
    def rows(self):
        rng=np.random.default_rng(4)
        return [dict(id=g+':0',group=g,split='train',frame=0,features=rng.normal(size=(12,308)),labels=np.array([0,2,1,3]*3)) for g in ('11','15')]
    def options(self):return dict(features='compact',kernel='linear',C=.1,classify=True,nms=.5,small_weight=2)
    def test_weights_only_positive_small_and_training_scaler(self):
        rows=self.rows();model=fit_filter(rows,self.options(),'blobs')
        self.assertEqual(model['weight_audit']['weighted_small'],6)
        self.assertEqual(model['weight_audit']['multiplier'],2)
        np.testing.assert_allclose(model['acceptance'][0].mean_,np.concatenate([r['features'][:,:20] for r in rows]).mean(axis=0))
        self.assertEqual(model['groups'],['11','15'])
    def test_reserved_and_degenerate_rejected(self):
        rows=self.rows();rows[0]['split']='final'
        with self.assertRaises(ValueError):fit_filter(rows,self.options(),'blobs')
        rows=self.rows()
        for row in rows:row['labels'][:]=0
        with self.assertRaises(ValueError):fit_filter(rows,self.options(),'blobs')

if __name__=='__main__':unittest.main()
