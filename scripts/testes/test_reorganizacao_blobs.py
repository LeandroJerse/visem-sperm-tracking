import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from algoritmos.hibridos import proveniencia
from scripts.hibridos.plano_blobs import candidates


class MigrationAndBlobsTests(unittest.TestCase):
    def test_only_box_margin_changes(self):
        base = {'config': {'family': 'blobs', 'classic': {'caixa': {'modo': 'margem', 'pixels': 6}, 'parametros': {'area_minima': 32}}}, 'options': {'C': 10}, 'threshold': 1}
        original = deepcopy(base)
        rows = candidates(base)
        self.assertEqual(base, original)
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]['config'], base['config'])
        for row in rows:
            row = deepcopy(row);row.pop('id')
            row['config']['classic']['caixa']['pixels'] = 6
            self.assertEqual(row, base)

    def test_registered_move_preserves_hash_guard(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder);live = root/'new.py';live.write_bytes(b'new imports')
            old = b'old imports';expected = proveniencia.hashlib.sha256(old).hexdigest()
            with ZipFile(root/'archive.zip', 'w') as archive:archive.writestr('old.py', old)
            record = root/'record.json'
            record.write_text(json.dumps({'archives': {'old.py': {'sha256': expected, 'archive': 'archive.zip', 'member': 'old.py'}}, 'mapping': {'old.py': 'new.py'}, 'current_sources': {'new.py': proveniencia.digest(live)}}), encoding='utf-8')
            with patch.object(proveniencia, 'ROOT', root), patch.object(proveniencia, 'RECORD', record):
                self.assertEqual(proveniencia.verify_source('old.py', expected), live)
                live.write_bytes(b'unregistered change')
                with self.assertRaises(ValueError):proveniencia.verify_source('old.py', expected)


if __name__ == '__main__':unittest.main()
