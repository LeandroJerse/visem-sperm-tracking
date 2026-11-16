import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import cv2,numpy as np
from scripts.temporais.planos import save,read
from scripts.analise.avaliacao_temporal import evaluate_predictions
from scripts.analise.revisoes.paineis.relatorio_corrigido import report


class Report(unittest.TestCase):
    def test_saved_outputs_only_and_final_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            batch=Path(directory);(batch/'imagens').mkdir()
            cv2.imwrite(str(batch/'imagens/a.png'),np.zeros((516,1280,3),np.uint8))
            row=dict(id='14:0',participant='14',annotations=[[0,1,1,10,10]],boxes=[[1,1,10,10]],labels=[0],label_semantics='native_classes')
            summary=evaluate_predictions([row],{'14:0':row['annotations']})
            trials=[dict(id=c,condition=dict(id=c,k=1,method='mean'),summary=summary,seconds=None) for c in ('frozen','k1','r4c01')]
            save(batch/'plano.json',dict(family='blobs',variant='classico',phase='final',evaluation_scope='final_historically_exposed',conditions=[t['condition'] for t in trials],freeze=dict(winner='frozen')))
            save(batch/'resumo.json',dict(trials=trials,bootstrap={}))
            save(batch/'imagens/manifesto.json',[dict(config='frozen',participant='14',frame=0,src='a.png')])
            with patch('scripts.pequenos.paineis.painel.Predictor',side_effect=AssertionError('no inference')):
                report(batch)
            self.assertEqual(read(batch/'verificacao_pdf.json')['pages'],6)
            self.assertTrue((batch/'relatorio.pdf').exists())
            import pypdfium2 as pdfium
            document=pdfium.PdfDocument(str(batch/'relatorio.pdf'))
            text='\n'.join(page.get_textpage().get_text_range() for page in document)
            document.close()
            self.assertIn('Clássico: sem treinamento SVM',text)


if __name__=='__main__':unittest.main()

