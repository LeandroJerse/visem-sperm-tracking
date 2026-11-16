import unittest
from unittest.mock import patch
import numpy as np
import tempfile,joblib
from pathlib import Path
from scripts.temporais.planos import ROOT,save
from scripts.temporais.frames import file_digest
from algoritmos.hibridos import limiarizacao,blobs,watershed
from algoritmos.classicos.pequenos import profiles

class IntegrationTests(unittest.TestCase):
    def test_public_loader_accepts_verified_small_model_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as folder:
            path=Path(folder)/'selected.joblib'
            joblib.dump(dict(schema='small_individuals_v1',family='blobs',config={'family':'blobs'},runtime_hashes={},runtime_versions={}),path)
            save(path.with_suffix('.json'),dict(sha256=file_digest(path)))
            self.assertEqual(blobs.load_model(path)['family'],'blobs')
            with self.assertRaises(ValueError):watershed.load_model(path)
    def test_opt_in_dispatch_and_legacy_unchanged(self):
        image=np.zeros((20,20,3),np.uint8)
        expected=np.array([[1.,1,4,4]])
        for module in (limiarizacao,blobs,watershed):
            config=dict(family=module.FAMILY)
            with patch.object(module.comum,'propose',return_value=expected):
                np.testing.assert_array_equal(module.generate_candidates(image,config),expected)
            with patch('algoritmos.hibridos.pequenos.candidates',return_value=expected) as dispatch:
                out=module.generate_candidates(image,{**config,'pequenos':dict(profile=profiles(module.FAMILY)[0])})
                np.testing.assert_array_equal(out,expected);dispatch.assert_called_once()

if __name__=='__main__':unittest.main()
