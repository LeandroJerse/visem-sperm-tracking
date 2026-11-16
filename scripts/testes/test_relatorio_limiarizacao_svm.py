"""PDF generation must handle blocked training and preserve experiment files."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from pypdf import PdfReader
from scripts.analise.relatorio_limiarizacao_svm import generate_report


class ReportTests(unittest.TestCase):
    def test_blocked_round_without_model_or_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/'round9'
            (root/'candidate/training').mkdir(parents=True)
            (root/'candidate/extraction').mkdir()
            files = {
                'plan.json': {'configurations': {'candidate': {}}},
                'candidate/training/execution.json': {'status': 'failed', 'error': 'Missing class in fold'},
                'candidate/extraction/cache.json': {'matched_by_group_class': {'11': {'0': 20, '1': 0, '2': 3}}},
            }
            for name,data in files.items():
                (root/name).write_text(json.dumps(data),encoding='utf-8')
            before = {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files}
            pdf = generate_report(root)
            text = '\n'.join(p.extract_text() for p in PdfReader(pdf).pages)
            self.assertIn('Bloqueado',text)
            self.assertIn('Missing class in fold',text)
            self.assertIn('Participante',text)
            metadata = json.loads((root/'relatorio_pdf.json').read_text(encoding='utf-8'))
            self.assertEqual(metadata['sources_sha256'],before)
            for name,digest in before.items():
                self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),digest)
            with self.assertRaises(FileExistsError):
                generate_report(root)
            self.assertEqual(hashlib.sha256(pdf.read_bytes()).hexdigest(),metadata['pdf_sha256'])


if __name__ == '__main__':
    unittest.main()
