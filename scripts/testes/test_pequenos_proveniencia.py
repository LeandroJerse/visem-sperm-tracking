import tempfile,unittest
from pathlib import Path
from scripts.temporais.planos import ROOT,save
from scripts.temporais.frames import file_digest
from scripts.pequenos.registros import verify_inputs,source_hashes
from scripts.pequenos.treinamento import save_selected_model

class ProvenanceTests(unittest.TestCase):
    def test_changed_png_rejected_before_cache(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as folder:
            image=Path(folder)/'input.png';image.write_bytes(b'original');request=Path(folder)/'request.json'
            save(request,dict(images=[dict(id='11:0',path=str(image),sha256=file_digest(image))]))
            verify_inputs(request);image.write_bytes(b'changed')
            with self.assertRaises(ValueError):verify_inputs(request)
    def test_metric_and_training_sources_in_manifest(self):
        sources=source_hashes()
        for path in ('scripts/temporais/treinamento.py','scripts/analise/avaliacao_individuos.py','scripts/analise/avaliacao_deteccao.py'):
            self.assertIn(path,sources)
    def test_selected_artifact_tamper_not_legitimized(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as folder:
            path=Path(folder)/'selected.joblib';model=dict(groups=['11'],threshold=.1,options={'C':1})
            save_selected_model(path,model,{'C':1},'key');before=path.with_suffix('.json').read_bytes()
            path.write_bytes(path.read_bytes()+b'tamper')
            with self.assertRaises(ValueError):save_selected_model(path,model,{'C':1},'key')
            self.assertEqual(before,path.with_suffix('.json').read_bytes())

if __name__=='__main__':unittest.main()
