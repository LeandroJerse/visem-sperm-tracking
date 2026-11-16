import unittest
from scripts.hibridos.plano_limiarizacao import candidates, choose


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.base={'config':{'family':'limiarizacao','method':'sauvola','margin':3},
                   'options':{'features':'compact','kernel':'linear','C':.1},'threshold':1.}

    def test_geometry_changes_only_margin(self):
        for row in candidates(1,self.base):
            self.assertEqual(row['options'],self.base['options'])
            self.assertEqual({k:v for k,v in row['config'].items() if k!='margin'},
                             {k:v for k,v in self.base['config'].items() if k!='margin'})
        self.assertEqual(self.base['config']['margin'],3)

    def test_control_is_first_and_freeze_has_one_candidate(self):
        for n in range(1,6):
            self.assertEqual(candidates(n,self.base)[0]['config'],self.base['config'])
        self.assertEqual(len(candidates(5,self.base)),1)

    def test_validation_cannot_select(self):
        with self.assertRaises(ValueError):choose([{'selection_split':'validation'}])

    def test_tie_retains_previous_control(self):
        rows=[{'id':i,'selection_split':'train_oof','oof':{'aggregate':{'por_grupo':{'individuos':{'f1':.5}}}}} for i in (1,2)]
        self.assertEqual(choose(rows)['id'],1)

    def test_segmentation_changes_one_parameter(self):
        for row in candidates(2,self.base)[1:]:
            keys=set(row['config'])|set(self.base['config'])
            self.assertEqual(sum(row['config'].get(k)!=self.base['config'].get(k) for k in keys),1)


if __name__=='__main__':unittest.main()
