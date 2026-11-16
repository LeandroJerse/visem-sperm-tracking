"""The report must be rebuildable without training or inference."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import cv2
import numpy as np
from scripts.temporais.planos import save,read
from scripts.pequenos.executar import finish
from scripts.pequenos.diagnostico import stage_coverage
from scripts.analise.relatorio_pequenos import report_batch


class ReportTests(unittest.TestCase):
    def test_saved_results_only(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()/'tmp') as folder:
            batch=Path(folder);image=batch/'image.png'
            cv2.imencode('.png',np.zeros((32,32,3),np.uint8))[1].tofile(image)
            row=dict(id='11:0',participant='11',frame_index=0,image_path=str(image),
                     annotations=[[2,4,4,8,8]],boxes=[[4,4,8,8]],labels=[0],scores=[1.],
                     label_semantics='individual_only',stages={'proposals':[[4,4,8,8]],'individual_output':[[4,4,8,8]]})
            row['stage_coverage']=stage_coverage(row['annotations'],row['stages'])
            plan=dict(round=0,family='blobs',variant='hibrido',samples=[{'id':'11:0'}],
                      conditions=[dict(id='k1',k=1,method='mean')],evaluation_scope='development_NOT_OOF')
            save(batch/'plano.json',plan)
            with patch('scripts.pequenos.executar.subprocess.run',side_effect=AssertionError('inference forbidden')):
                finish(batch,plan,{'k1':[row]},{'k1':.1})
                before=(batch/'resumo.json').read_bytes();report_batch(batch)
                self.assertEqual(before,(batch/'resumo.json').read_bytes())
            self.assertTrue((batch/'imagens/index.html').exists())
            self.assertEqual(read(batch/'verificacao_pdf.json')['pages'],5)
            self.assertEqual(read(batch/'resumo.json')['trials'][0]['summary']['aggregate']['por_grupo']['individuos']['f1'],1)

if __name__=='__main__':unittest.main()
