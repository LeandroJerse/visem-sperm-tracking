"""Blobs temporal equivalence on synthetic pixels; no dataset or fitting."""
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import cv2
from scripts.temporais.blobs import load_reference, predict_window, config_digest
from algoritmos.hibridos.comum import classic_result
from algoritmos.hibridos import blobs, blobs_classe0


def scene():
    image=np.zeros((120,160,3),np.uint8)
    for x,y,r in [(20,20,3),(60,60,5),(110,80,8)]:cv2.circle(image,(x,y),r,(230,230,230),-1)
    return image


def reference():
    root=Path(__file__).resolve().parents[2]
    plan=json.loads((root/'scripts/blobs/videos/plano_final.json').read_text(encoding='utf-8'))
    item=next(c for c in plan['configuracoes'] if c['id']=='s052')
    cfg={'family':'blobs','classic':item}
    return dict(id='synthetic/blobs',family='blobs',variant='classico',loader='native_classic',config=cfg,config_sha256=config_digest(cfg))


def temporal(ref,k=1):
    return dict(family='blobs',variant=ref['variant'],reference_id=ref['id'],k=k,method='mean')


class BlobsTests(unittest.TestCase):
    def test_classic_k1_and_k3_equal_native(self):
        ref=reference();loaded=load_reference(ref);image=scene();before=image.copy()
        direct=classic_result(image,ref['config'],'blobs')
        self.assertGreater(len(direct.deteccoes),0)
        for k in [1,3]:
            result=predict_window([image]*k,0,loaded,temporal(ref,k))
            np.testing.assert_array_equal(result['boxes'],[[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in direct.deteccoes])
            np.testing.assert_array_equal(result['labels'],[int(d.classe) for d in direct.deteccoes])
            self.assertIsNone(result['scores'])
        np.testing.assert_array_equal(image,before)

    def test_empty_and_family_guards(self):
        ref=reference();loaded=load_reference(ref)
        result=predict_window([np.zeros_like(scene())],0,loaded,temporal(ref))
        self.assertEqual(result['boxes'].shape,(0,4))
        for changes in [dict(family='limiarizacao'),dict(variant='hibrido'),dict(reference_id='other')]:
            with self.assertRaises(ValueError):predict_window([scene()],0,loaded,{**temporal(ref),**changes})
        for changes in [dict(family='watershed'),dict(loader='arbitrary'),dict(config_sha256='0'*64),dict(config={})]:
            with self.assertRaises(ValueError):load_reference({**ref,**changes})

    def test_hybrid_routes_preserve_labels_and_scores(self):
        for module,loader,schema,semantics in [
            (blobs,'algoritmos.hibridos.blobs',None,'native_classes'),
            (blobs_classe0,'algoritmos.hibridos.blobs_classe0','blobs_class0_v1','individual_only')]:
            cfg={'family':'blobs'}
            ref=dict(id='synthetic/hybrid',family='blobs',variant='hibrido',loader=loader,config=cfg,config_sha256=config_digest(cfg))
            model=dict(config=cfg,schema=schema)
            expected=(np.array([[10.,10.,5.,5.]]),np.array([0]),np.array([2.5]))
            with patch('scripts.temporais.blobs._load_hybrid',return_value=model):loaded=load_reference(ref)
            with patch.object(module,'predict',return_value=expected) as call:
                result=predict_window([scene()],0,loaded,temporal(ref))
                np.testing.assert_array_equal(call.call_args.args[0],scene())
            for key,value in zip(('boxes','labels','scores'),expected):np.testing.assert_array_equal(result[key],value)
            self.assertEqual(result['label_semantics'],semantics)

    def test_incomplete_hybrid_and_missing_classic_parameters(self):
        ref=reference();ref['config']['classic'].pop('caixa');ref['config_sha256']=config_digest(ref['config'])
        with self.assertRaises(ValueError):load_reference(ref)
        cfg={'family':'blobs'}
        with self.assertRaises(ValueError):load_reference(dict(id='missing',family='blobs',variant='hibrido',loader='algoritmos.hibridos.blobs',config=cfg,config_sha256=config_digest(cfg)))

    def test_recovery_configuration_cannot_use_generic_pipeline(self):
        from algoritmos.hibridos import temporal as adapter
        cfg={'family':'blobs','schema':'recovery_v1'}
        model={'config':cfg}
        with patch.object(blobs,'predict',return_value=(np.empty((0,4)),np.empty(0,int),np.empty(0))) as call:
            with self.assertRaisesRegex(ValueError,'recovery'):
                adapter.predict([scene()],0,model,dict(family='blobs',variant='hibrido',k=1,method='mean'),'blobs')
            call.assert_not_called()

    def test_bad_model_hash_rejected_before_native_load(self):
        root=Path(__file__).resolve().parents[2]/'tmp'
        root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root,prefix='temporal-blobs-') as directory:
            Path(directory,'model.joblib').write_bytes(b'invalid artifact')
            cfg={'family':'blobs'}
            ref=dict(id='invalid',family='blobs',variant='hibrido',loader='algoritmos.hibridos.blobs',
                     config=cfg,config_sha256=config_digest(cfg),model_path=directory,
                     model_sha256='0'*64,metadata_sha256='0'*64)
            with patch.object(blobs,'load_model') as loader:
                with self.assertRaisesRegex(ValueError,'hash mismatch'):load_reference(ref)
                loader.assert_not_called()


if __name__=='__main__':unittest.main()
