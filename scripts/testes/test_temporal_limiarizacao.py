"""Temporal/native equivalence on synthetic images; no research dataset."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from algoritmos.classicos.limiarizacao import ConfiguracaoLimiarizacao, ConfiguracaoMorfologia, detectar
from algoritmos.classicos.classificacao import ConfiguracaoArea
from algoritmos.hibridos import limiarizacao as native
from scripts.temporais.limiarizacao import load_reference, predict_window


def fingerprint(config):
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def scene():
    image = np.zeros((80, 100, 3), np.uint8)
    image[10:15, 10:15] = 180
    image[30:40, 40:50] = 200
    return image


def classic_config():
    off = ConfiguracaoMorfologia('elipse', 3, 0)
    return ConfiguracaoLimiarizacao('manual','claro',100,off,off,8,1,None,ConfiguracaoArea(30,150))


def reference(variant='classico'):
    cfg = ({'family':'limiarizacao','classic':{'parametros':asdict(classic_config())}}
           if variant=='classico' else {'family':'limiarizacao','method':'otsu','min_area':1,'margin':0})
    return dict(id='synthetic/'+variant, family='limiarizacao', variant=variant,
                config=cfg, config_sha256=fingerprint(cfg),
                loader='native_classic' if variant=='classico' else 'algoritmos.hibridos.limiarizacao')


def temporal(ref, k=1):
    return dict(family='limiarizacao', variant=ref['variant'], reference_id=ref['id'], k=k, method='mean')


class Acceptance:
    def decision_function(self, x):
        return np.full(len(x), 2.)


class Classification:
    def predict(self, x):
        return np.where(x[:,2] < 8, 2, 0)


class IntegrationTests(unittest.TestCase):
    def test_classic_k1_exact_and_no_mutation(self):
        ref=reference(); loaded=load_reference(ref); image=scene(); before=image.copy()
        result=predict_window([image],0,loaded,temporal(ref))
        direct=detectar(image,classic_config())
        np.testing.assert_array_equal(result['boxes'],[[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in direct.deteccoes])
        np.testing.assert_array_equal(result['labels'],[int(d.classe) for d in direct.deteccoes])
        self.assertIsNone(result['scores'])
        np.testing.assert_array_equal(image,before)
        self.assertEqual(ref,reference())

    def test_hybrid_k1_exact_with_deterministic_heads(self):
        ref=reference('hibrido')
        model=dict(config=ref['config'],dimensions=20,threshold=0,acceptance=Acceptance(),classification=Classification())
        # Only the trusted artifact loading boundary is stubbed; segmentation,
        # features, rejection, classes and NMS run through the native pipeline.
        with patch('scripts.temporais.limiarizacao._load_hybrid',return_value=model):
            loaded=load_reference(ref)
        result=predict_window([scene()],0,loaded,temporal(ref))
        direct=native.predict(scene(),model)
        self.assertGreater(len(direct[0]),0)
        for field,expected in zip(('boxes','labels','scores'),direct):
            np.testing.assert_array_equal(result[field],expected)
        multiple=predict_window([scene()]*3,1,loaded,temporal(ref,3))
        for field,expected in zip(('boxes','labels','scores'),direct):
            np.testing.assert_array_equal(multiple[field],expected)
        empty=predict_window([np.zeros_like(scene())],0,loaded,temporal(ref))
        self.assertEqual(empty['boxes'].shape,(0,4))

    def test_algorithm_adapters_do_not_depend_on_scripts(self):
        import ast
        root=Path(__file__).resolve().parents[2]
        for name in ['algoritmos/classicos/temporal.py','algoritmos/hibridos/temporal.py']:
            tree=ast.parse((root/name).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    self.assertFalse(any(alias.name.startswith('scripts') for alias in node.names))
                if isinstance(node,ast.ImportFrom):
                    self.assertFalse((node.module or '').startswith('scripts'))

    def test_empty_and_temporal_classic(self):
        ref=reference(); loaded=load_reference(ref)
        for frames in [[np.zeros_like(scene())],[scene()]*3]:
            result=predict_window(frames,0,loaded,temporal(ref,len(frames)))
            self.assertEqual(result['boxes'].shape[1],4)
            self.assertTrue(np.all(result['boxes'][:,:2]>=0))
        empty=predict_window([np.zeros_like(scene())],0,loaded,temporal(ref))
        self.assertEqual(empty['boxes'].shape,(0,4))

    def test_wrong_family_variant_reference_or_missing_parameters(self):
        ref=reference()
        for bad in [{**ref,'family':'blobs'},{**ref,'loader':'arbitrary.module'},
                    {**ref,'config':{}},{**ref,'config_sha256':'0'*64}]:
            with self.assertRaises(ValueError):load_reference(bad)
        loaded=load_reference(ref)
        for changes in [dict(family='watershed'),dict(variant='hibrido'),dict(reference_id='other')]:
            with self.assertRaises(ValueError):
                predict_window([scene()],0,loaded,{**temporal(ref),**changes})
        loaded['config']['classic']['parametros']['limiar_manual']=200
        with self.assertRaises(ValueError):predict_window([scene()],0,loaded,temporal(ref))

    def test_incomplete_hybrid_artifact_rejected(self):
        with self.assertRaises(ValueError):load_reference(reference('hibrido'))

    def test_wrong_artifact_hash_fails_before_unpickling(self):
        root=Path(__file__).resolve().parents[2]/'tmp'
        root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root,prefix='temporal-model-test-') as directory:
            Path(directory,'model.joblib').write_bytes(b'not a model')
            ref={**reference('hibrido'),'model_path':directory,'model_sha256':'0'*64,'metadata_sha256':'0'*64}
            with patch.object(native,'load_model') as loader:
                with self.assertRaisesRegex(ValueError,'hash mismatch'):load_reference(ref)
                loader.assert_not_called()


if __name__=='__main__':unittest.main()
