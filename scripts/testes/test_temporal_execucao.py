import unittest
from scripts.temporais.executar import preflight
from scripts.temporais.planos import build_round_plan

class ExecutorTests(unittest.TestCase):
    def test_preflight_rejects_invalid_before_data_access(self):
        ref={'family':'blobs','variant':'classico','id':'x'}
        p=build_round_plan(1,'blobs','classico',ref,{})
        p['conditions']*=2
        with self.assertRaises(ValueError):preflight(p)
        p['round']=9
        with self.assertRaises(ValueError):preflight(p)

if __name__=='__main__':unittest.main()
