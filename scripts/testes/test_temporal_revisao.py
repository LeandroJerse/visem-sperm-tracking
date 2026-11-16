import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scripts.temporais.executar import finish
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.temporais.ciclo_treino import classic_nested
from scripts.temporais.frames import file_digest


class ReviewTests(unittest.TestCase):
    def test_missing_cases_rejected_before_writes(self):
        row=dict(id='a',participant='11',annotations=[[0,0,0,10,10]],boxes=[[0,0,10,10]],labels=[0])
        with self.assertRaises(ValueError):evaluate_predictions([row],{'a':row['annotations'],'b':row['annotations']})
        plan=dict(samples=[{'id':'a'},{'id':'b'}],conditions=[{'id':'k1'}])
        with patch('scripts.temporais.executar.save',side_effect=AssertionError('must validate before writing')):
            with self.assertRaises(ValueError):finish(Path('unused'),plan,{'k1':[row]}, {})

    def test_nested_tie_prefers_smaller_window(self):
        good=[dict(id=g,participant=g,annotations=[[0,0,0,10,10]],boxes=[[0,0,10,10]],labels=[0]) for g in ('11','15')]
        bad=[dict(r,boxes=[],labels=[]) for r in good]
        predictions={'k1':bad,'aligned_mean_k9':good,'mean_k3':good}
        _,folds=classic_nested(predictions,[dict(id=cid,k=k) for cid,k in [('k1',1),('aligned_mean_k9',9),('mean_k3',3)]])
        self.assertTrue(all(r['chosen']['id']=='mean_k3' for r in folds))

    def test_record_identity_checks_data_and_all_dependencies(self):
        from scripts.temporais.treinamento import record_identity
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory:
            path=Path(directory)/'source';path.write_bytes(b'original')
            sample={f'{kind}_{suffix}':value for kind in ('video','annotation') for suffix,value in [('path',str(path)),('sha256',file_digest(path))]}
            identity=record_identity({},dict(k=1,method='mean'),[sample])
            self.assertTrue(any(k.startswith('algoritmos/classicos/') for k in identity['code']))
            self.assertIn('scripts/temporais/frames.py',identity['code']);self.assertIn('environment',identity)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):record_identity({},dict(k=1,method='mean'),[sample])

if __name__=='__main__':unittest.main()
