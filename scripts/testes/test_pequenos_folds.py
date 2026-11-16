import tempfile,unittest
from pathlib import Path
import numpy as np
from scripts.pequenos.treinamento import TrainingContext

class FoldTests(unittest.TestCase):
    def test_outer_group_excluded_from_scaler_and_cache_identity(self):
        groups=['11','15','19','21','22','23','35','36','60'];rng=np.random.default_rng(2)
        rows=[dict(id=g+':0',group=g,split='train',frame=0,features=rng.normal(size=(6,308))+i,labels=np.array([0,2,1,3,3,3]),fingerprint='test',boxes=np.array([[i,0,2,2] for i in range(6)])) for i,g in enumerate(groups)]
        with tempfile.TemporaryDirectory(dir=Path.cwd()/'tmp') as folder:
            plan=dict(reference=dict(family='blobs',config=dict(family='blobs'),loader='test'),options=dict(features='compact',kernel='linear',C=.1,classify=False),model_directory=folder,fit_budget=3,conditions=[dict(id='k1',small_weight=1,profile=None,box_scale=1,k=1)])
            ctx=TrainingContext({'k1':rows},plan);model,key=ctx.fit('k1',.1,groups[:-1])
            np.testing.assert_allclose(model['acceptance'][0].mean_,np.concatenate([r['features'][:,:20] for r in rows[:-1]]).mean(axis=0))
            self.assertNotIn('60',model['groups'])
            with self.assertRaises(ValueError):ctx.score('k1',.1,groups,['60'])
            clone=TrainingContext({'k1':rows},plan);_,again=clone.fit('k1',.1,groups[:-1]);self.assertEqual(key,again);self.assertEqual(clone.fits,0)

if __name__=='__main__':unittest.main()
