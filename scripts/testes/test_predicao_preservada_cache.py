"""Compare cached scoring to original inference with swapped cuts and models."""
import unittest
from copy import deepcopy
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from scripts.hibridos.predicao_preservada_cache import PredictionCache
from algoritmos.hibridos.blobs_preservacao import predict_records
from scripts.testes.test_blobs_recuperacao import config


class PredictionCacheTests(unittest.TestCase):
    def test_rbf_equivalence_across_cuts_and_models(self):
        rng=np.random.default_rng(42);x=rng.normal(size=(50,4));y=(x[:,0]>0).astype(int)
        accept=make_pipeline(StandardScaler(),SVC()).fit(x,y)
        classify=make_pipeline(StandardScaler(),SVC()).fit(x,np.where(y,2,0))
        cfg=config();cfg['strategy']='preserve'
        raw={'acceptance':accept,'classification':classify,'dimensions':4,'groups':['11'],'config':deepcopy(cfg),'threshold':0.}
        base={**raw,'config':{**cfg,'recovery':None}}
        record={'boxes':np.array([[i*15,0,10,10] for i in range(12)],float),'features':x[:12],'origin':np.array([0]*3+[1]*9)}
        base_record={k:v[:3] for k,v in record.items()};cached=PredictionCache()
        for cut in (0.,.5,1.):
            extra={**raw,'config':{**cfg,'recovery_threshold':cut}}
            model={'base':base,'recovery':extra,'config':cfg,'groups':['11']}
            expected=predict_records(base_record,record,model);actual=cached.predict(base_record,record,model)
            for a,b in zip(actual,expected):np.testing.assert_array_equal(a,b)
        self.assertEqual(len(cached.extra),1)
        different=deepcopy(model)
        for a,b in zip(cached.predict(base_record,record,different),predict_records(base_record,record,different)):np.testing.assert_array_equal(a,b)
        self.assertEqual(len(cached.extra),2)
