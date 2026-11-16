import unittest
from scripts.analise.avaliacao_temporal import evaluate_predictions,paired_bootstrap
from scripts.temporais.planos import build_round_plan

class EvaluationTests(unittest.TestCase):
    def test_swap_duplicate_and_empty(self):
        annotations={'11:0':[[0,0,0,10,10]]}
        rows=[dict(id='11:0',participant='11',boxes=[[0,0,10,10]]*2,labels=[2,2])]
        result=evaluate_predictions(rows,annotations)
        self.assertEqual(result['aggregate']['por_grupo']['individuos']['tp'],1)
        self.assertEqual(result['aggregate']['por_grupo']['individuos']['fp'],1)
        self.assertEqual(result['aggregate']['classificacao_individuos']['pares_incorretos'],1)
        empty=evaluate_predictions([dict(id='11:0',participant='11',boxes=[],labels=[])],{'11:0':[]})
        self.assertIsNone(empty['aggregate']['por_grupo']['individuos']['f1'])
        with self.assertRaises(ValueError):evaluate_predictions(rows,{})

    def test_bootstrap_identical_and_plan_limits(self):
        rows=[]
        for group in ['11','15']:
            for cid in ['control','candidate']:
                rows.append(dict(participant=group,config_id=cid,tp=4,fp=1,fn=2))
        result=paired_bootstrap(rows,'control')
        self.assertEqual(result['candidate']['interval_95'],[0.,0.])
        ref={'family':'blobs','variant':'classico','id':'x'}
        plan=build_round_plan(1,'blobs','classico',ref,{})
        self.assertEqual(len(plan['conditions']),16)
        with self.assertRaises(ValueError):build_round_plan(7,'blobs','classico',ref,{})

if __name__=='__main__':unittest.main()
