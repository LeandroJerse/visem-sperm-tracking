import unittest
from scripts.pequenos.ciclo import conditions_for,validate_cycle_plan

class CycleTests(unittest.TestCase):
    def baseline(self):return dict(family='blobs',variant='hibrido',conditions=[dict(id='k1',k=1,method='mean'),dict(id='extreme_k3',k=3,method='max')],frozen_winner='extreme_k3')
    def test_round1_control_and_six_profiles(self):
        rows=conditions_for(1,self.baseline(),None)
        self.assertEqual(len(rows),7);self.assertEqual(rows[0]['id'],'k1')
        self.assertTrue(all(r['k']==1 for r in rows))
    def test_round4_factorial_and_dedup(self):
        base=self.baseline();first=conditions_for(1,base,None)[1]
        previous=dict(trials=[dict(id='k1',condition=conditions_for(1,base,None)[0],summary={'aggregate':{'por_grupo':{'individuos':{'f1':.9}}}}),dict(id=first['id'],condition=first,summary={'aggregate':{'por_grupo':{'individuos':{'f1':.8}}}})])
        self.assertEqual(len(conditions_for(4,base,previous)),8)
        base['frozen_winner']='k1';self.assertEqual(len(conditions_for(4,base,previous)),4)
    def test_guardrails(self):
        with self.assertRaises(ValueError):validate_cycle_plan(dict(round=6))

if __name__=='__main__':unittest.main()
