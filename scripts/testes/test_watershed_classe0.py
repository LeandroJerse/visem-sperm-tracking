import unittest
import numpy as np
from algoritmos.hibridos import watershed_classe0 as model

class ClassZeroTests(unittest.TestCase):
    def record(self):
        rng=np.random.default_rng(42)
        return dict(split='train',group='11',video_id='11',frame=0,
                    features=rng.normal(size=(6,308)),labels=np.array([0,0,1,2,3,-1]),
                    boxes=np.array([[i*15,0,10,10] for i in range(6)]),extra_negatives=np.empty((0,308)))
    def test_binary_reference_and_empty_inference(self):
        record=self.record(); original=record['labels'].copy()
        fitted=model.train([record],dict(features='compact',kernel='linear',C=1.),{'family':'watershed'},0,.5,False)
        np.testing.assert_array_equal(original,record['labels'])
        self.assertEqual(fitted['counts']['positive0'],2)
        self.assertEqual(fitted['counts']['non_target'],3)
        self.assertTrue(all(model.predict_record(record,fitted)[1]==0))
        self.assertEqual(len(model.predict_record(dict(boxes=np.empty((0,4)),features=np.empty((0,308))),fitted)[0]),0)
    def test_reject_nontraining_and_wrong_family(self):
        r=self.record();r['split']='validation'
        with self.assertRaises(ValueError):model.train([r],dict(features='compact',kernel='linear',C=1.),{'family':'watershed'},0,.5,False)
        with self.assertRaises(ValueError):model.train([self.record()],dict(features='compact',kernel='linear',C=1.),{'family':'blobs'},0,.5,False)

if __name__=='__main__':unittest.main()
