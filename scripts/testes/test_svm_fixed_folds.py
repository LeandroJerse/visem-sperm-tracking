"""Group identity must stay fixed when proposal counts change."""
import unittest
import numpy as np
from algoritmos.hibridos.svm_fixed_folds import fixed_splits, train_fixed_model


class FixedFoldTests(unittest.TestCase):
    def test_fixed_groups_and_rejection_of_missing_classes_or_groups(self):
        y=np.array([0,1,2,0,1,2]);g=np.array(['a']*3+['b']*3)
        folds=fixed_splits(y,g,[['a'],['b']])
        self.assertEqual(set(g[folds[0][1]]),{'a'})
        repeated=fixed_splits(np.repeat(y,2),np.repeat(g,2),[['a'],['b']])
        self.assertEqual(set(np.repeat(g,2)[repeated[0][1]]),{'a'})
        for partitions in [[['a'],['a','b']],[['a'],['c']]]:
            with self.assertRaises(ValueError):fixed_splits(y,g,partitions)
        with self.assertRaises(ValueError):fixed_splits(np.array([0,0,0,1,1,2]),g,[['a'],['b']])

    def test_training_uses_fold_local_scaling_then_full_refit(self):
        y=np.tile([0,1,2],4);g=np.repeat(['a','b','c','d'],3)
        x=np.column_stack([y+np.arange(12)*.01]*7)
        model,report=train_fixed_model(x,y,g,'test',[['a','b'],['c','d']])
        self.assertEqual(report['folds'][0]['validation_groups'],['a','b'])
        np.testing.assert_allclose(model.pipeline.named_steps['scale'].mean_,x.mean(axis=0))
        self.assertEqual(model.predict(x,'test').shape,(12,))
        self.assertEqual(report['fold_protocol'],'explicit_participants_v1')


if __name__ == '__main__':unittest.main()
