import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import cv2,numpy as np
from scripts.temporais.planos import save,read
from scripts.temporais.executar import finish


class ReportTests(unittest.TestCase):
    def test_final_report_focus_preserves_frozen_choice(self):
        from scripts.analise.relatorio_temporal import report_focus
        def trial(cid,score):
            return dict(id=cid,summary={'aggregate':{'por_grupo':{'individuos':{'f1':score}}}})
        rows=[trial('k1',.7),trial('mean_k3',.8)]
        selected,caption=report_focus({'phase':'final','freeze':{'winner':'k1'}},rows)
        self.assertEqual(selected['id'],'k1')
        self.assertIn('congelada',caption)
        with self.assertRaises(ValueError):report_focus({'phase':'final','freeze':{'winner':'missing'}},rows)

    def test_artifacts_from_predictions_without_fit_or_detector(self):
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(prefix='revisão temporal ',dir='tmp') as directory:
            batch=Path(directory);image=batch/'alvo original.png';cv2.imencode('.png',np.zeros((80,100,3),np.uint8))[1].tofile(image)
            cfg=dict(id='k1',k=1,method='mean');plan=dict(family='blobs',variant='hibrido',round=0,evaluation_scope='synthetic',conditions=[cfg],samples=[{'id':'11:0'}])
            rows=[dict(id='11:0',participant='11',frame_index=0,image_path=str(image.resolve()),annotations=[[0,10,10,10,10],[2,30,30,10,10]],boxes=[[10,10,10,10]],labels=[2])]
            save(batch/'plano.json',plan)
            with patch('algoritmos.hibridos.individuos_temporal.fit_individual_filter',side_effect=AssertionError('must not train')),patch('algoritmos.hibridos.individuos_temporal.predict',side_effect=AssertionError('must not detect')):
                result=finish(batch,plan,{'k1':rows},{})
            self.assertAlmostEqual(result['trials'][0]['summary']['aggregate']['por_grupo']['individuos']['f1'],2/3)
            self.assertTrue((batch/'relatorio.pdf').exists());self.assertTrue((batch/'imagens/k1/11_0.png').exists())
            self.assertGreaterEqual(len(list((batch/'relatorios').glob('pagina_*.png'))),4)
            verification=read(batch/'verificacao_pdf.json')
            self.assertTrue(Path(verification['generator_archive']).is_file())
            self.assertIn('resumo.json',verification['input_sha256'])

if __name__=='__main__':unittest.main()
