"""Watershed temporal native-equivalence contracts."""
import unittest
import json
from pathlib import Path
import numpy as np
from algoritmos.hibridos.comum import classic_result
from scripts.temporais.watershed import load_reference,predict_window,config_digest
from scripts.testes.test_temporal_blobs import scene

class WatershedTests(unittest.TestCase):
    def test_classic_identity_and_separation(self):
        root=Path(__file__).resolve().parents[2]
        item=json.loads((root/'scripts/watershed/videos/plano_final.json').read_text(encoding='utf-8'))['configuracoes'][0]
        cfg={'family':'watershed','classic':item}
        ref=dict(id='synthetic/watershed',family='watershed',variant='classico',loader='native_classic',config=cfg,config_sha256=config_digest(cfg))
        loaded=load_reference(ref)
        for image in [scene(),np.zeros_like(scene())]:
            direct=classic_result(image,cfg,'watershed')
            for k in [1,3]:
                temporal=dict(family='watershed',variant='classico',reference_id=ref['id'],k=k,method='mean')
                result=predict_window([image]*k,0,loaded,temporal)
                np.testing.assert_array_equal(result['boxes'],np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in direct.deteccoes]).reshape(-1,4))
                np.testing.assert_array_equal(result['labels'],[int(d.classe) for d in direct.deteccoes])
        with self.assertRaises(ValueError):load_reference({**ref,'family':'blobs'})
        with self.assertRaises(ValueError):load_reference({**ref,'config_sha256':'0'*64})

if __name__=='__main__':unittest.main()
