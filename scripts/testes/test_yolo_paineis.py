import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from scripts.modernos.yolo.dataset import save,digest
from scripts.analise.yolo_documentacao import verify_saved_summary, gallery_keys


class SavedPanelTests(unittest.TestCase):
    def test_duplicate_control_does_not_cover_six_families(self):
        from scripts.analise.yolo_documentacao import verify_control_set
        with self.assertRaises(ValueError):verify_control_set([{'track':'same'}]*6,set('abcdef'))

    def test_stale_pdf_inputs_cannot_be_marked_complete(self):
        from scripts.analise.yolo_concluir import mark
        with TemporaryDirectory() as folder:
            batch=Path(folder);(batch/'resumo.json').write_text('{}');(batch/'relatorio.pdf').write_bytes(b'old pdf')
            (batch/'relatorios').mkdir();(batch/'relatorios/pagina_01.png').write_bytes(b'image')
            save(batch/'auditoria.json',dict(files={'resumo.json':digest(batch/'resumo.json')},videos=0))
            save(batch/'execucao.json',dict(status='pending'))
            save(batch/'verificacao_pdf.json',dict(pages=1,sha256=digest(batch/'relatorio.pdf'),input_sha256={'resumo.json':'stale'}))
            with self.assertRaises(ValueError):mark(batch)

    def test_gallery_distinguishes_raw_and_selected(self):
        self.assertEqual(gallery_keys({'brutas':[dict(id='13:0')],'yolo':[dict(id='13:0')]}),
                         {('brutas','13:0'),('yolo','13:0')})
    def test_modified_summary_rejected(self):
        rows=[dict(id='x',participant='13',boxes=[[0,0,10,10]],labels=[0],
                   annotations=[[2,0,0,10,10]],label_semantics='individual_only')]
        with self.assertRaises(ValueError):verify_saved_summary(rows,{'invalid':True})

    def test_valid_summary_matches_grouped_protocol(self):
        from scripts.analise.avaliacao_temporal import evaluate_predictions
        rows=[dict(id='x',participant='13',boxes=[[0,0,10,10]],labels=[0],
                   annotations=[[2,0,0,10,10]],label_semantics='individual_only')]
        summary=evaluate_predictions(rows,{'x':rows[0]['annotations']})
        verify_saved_summary(rows,summary)


if __name__=='__main__':unittest.main()
