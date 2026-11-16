import unittest
import numpy as np
from algoritmos.hibridos.individuos_temporal import fit_individual_filter,predict_record

class TrainingTests(unittest.TestCase):
    def record(self,group='11'):
        labels=np.array([0,1,2,3,-1]);features=np.zeros((5,308));features[:,0]=[2,-2,3,-3,100]
        return dict(id=group+':0',group=group,split='train',frame=0,features=features,labels=labels,
                    boxes=np.array([[i*20,0,10,10] for i in range(5)],float))

    def test_group_targets_and_no_label_mutation(self):
        record=self.record();before=record['labels'].copy()
        model=fit_individual_filter([record],dict(features='compact',kernel='linear',C=1.,classify=False),'blobs')
        self.assertEqual(model['counts']['positive0'],1);self.assertEqual(model['counts']['positive2'],1)
        self.assertEqual(model['counts']['negative'],2)
        np.testing.assert_array_equal(record['labels'],before)
        self.assertLess(model['acceptance'][0].mean_[0],10)
        boxes,labels,scores=predict_record(record,model,0.)
        self.assertGreater(len(boxes),0);self.assertTrue(np.isfinite(scores).all())

    def test_reserved_groups_or_missing_targets_rejected(self):
        with self.assertRaises(ValueError):fit_individual_filter([self.record('13')],{},'blobs')
        row=self.record();row['labels'][:]=3
        with self.assertRaises(ValueError):fit_individual_filter([row],dict(features='compact',kernel='linear',C=1.),'blobs')

    def test_threshold_after_nms_is_equivalent(self):
        row=self.record();model=fit_individual_filter([row],dict(features='compact',kernel='linear',C=1.,classify=True),'blobs')
        rng=np.random.default_rng(7)
        row['features']=rng.normal(size=(40,308));row['boxes']=np.column_stack([rng.integers(0,20,(40,2)),np.full((40,2),10)])
        full=predict_record(row,model,threshold=-np.inf)
        for cut in np.linspace(-2,2,17):
            direct=predict_record(row,model,threshold=cut);keep=full[2]>=cut
            for expected,actual in zip(direct,full):np.testing.assert_array_equal(expected,actual[keep])

if __name__=='__main__':unittest.main()
