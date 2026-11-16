import unittest
import numpy as np
from scripts.temporais.treinamento import fast_counts,cut_candidates
from scripts.analise.avaliacao_temporal import evaluate_predictions

class CalibrationTests(unittest.TestCase):
    def test_counts_match_protocol_random_and_swaps(self):
        rng=np.random.default_rng(42)
        for _ in range(40):
            truth=np.column_stack([rng.choice([0,1,2],12),rng.integers(0,50,(12,2)),rng.integers(5,20,(12,2))]).astype(float)
            boxes=truth[:,1:].copy();boxes[:6,:2]+=rng.integers(-2,3,(6,2));boxes[:,:2]=np.maximum(0,boxes[:,:2])
            labels=rng.choice([0,1,2],12)
            summary=evaluate_predictions([dict(id='a',participant='11',boxes=boxes.tolist(),labels=labels.tolist())],{'a':truth.tolist()})
            metric=summary['aggregate']['por_grupo']['individuos']
            self.assertEqual(fast_counts(truth,boxes,labels).tolist(),[metric[x] for x in ('tp','fp','fn')])
    def test_cuts_cover_all_scores_and_zero(self):
        cuts=cut_candidates([np.array([-2.,-1.,1.,3.])])
        self.assertIn(0.,cuts);self.assertLess(cuts[0],-2);self.assertGreater(cuts[-1],3)

if __name__=='__main__':unittest.main()
