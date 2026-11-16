"""End-to-end CLI tests on generated images and annotations only."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from scripts.testes.test_limiarizacao_hibrida import base_config
from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig
from scripts.limiarizacao.hibrido import main, read_manifest


class PipelineTests(unittest.TestCase):
    def test_feature_cache_reuse_and_stale_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, config, _ = self.fixture(root)
            common = ['--manifest', str(manifest), '--config', str(config)]
            with patch('scripts.limiarizacao.hibrido.train_model', side_effect=AssertionError('must not train')):
                self.assertEqual(main(['extract', *common, '--out', str(root/'cache')]), 0)
            training = ['train', *common, '--cache', str(root/'cache'), '--c', '1',
                        '--gamma', '.1', '--folds', '2', '--seed', '42']
            with patch('scripts.limiarizacao.hibrido.inspect_image', side_effect=AssertionError('must reuse cache')):
                self.assertEqual(main([*training, '--out', str(root/'trained')]), 0)
            (root/'0.txt').write_text('')
            self.assertEqual(main([*training, '--out', str(root/'stale')]), 1)

    def test_feature_cache_rejects_tampering_and_config_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, config, _ = self.fixture(root)
            common = ['--manifest', str(manifest), '--config', str(config)]
            self.assertEqual(main(['extract', *common, '--out', str(root/'cache')]), 0)
            training = ['train', *common, '--cache', str(root/'cache'), '--c', '1',
                        '--gamma', '.1', '--folds', '2', '--seed', '42']
            original = config.read_text()
            data = json.loads(original)
            data['contrast_radius'] = 5
            config.write_text(json.dumps(data))
            self.assertEqual(main([*training, '--out', str(root/'different')]), 1)
            config.write_text(original)
            with (root/'cache'/'features.npz').open('ab') as handle:
                handle.write(b'tamper')
            self.assertEqual(main([*training, '--out', str(root/'tampered')]), 1)

    def test_extraction_keeps_unmatched_candidates_without_training(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, config, _ = self.fixture(root)
            for index in range(4):
                (root/f'{index}.txt').write_text('')
            with patch('scripts.limiarizacao.hibrido.train_model', side_effect=AssertionError('must not train')):
                self.assertEqual(main(['extract', '--manifest', str(manifest), '--config', str(config),
                                       '--out', str(root/'cache')]), 0)
            with np.load(root/'cache'/'features.npz', allow_pickle=False) as data:
                self.assertEqual(data['features'].shape, (12, 7))
                self.assertTrue(np.all(data['labels'] == -1))
            report = json.loads((root/'cache'/'cache.json').read_text())
            self.assertEqual(report['assignment_counts'], {'unmatched': 12})
            self.assertEqual(len(report['sources']), 4)

    def fixture(self, root):
        samples = []
        for index in range(5):
            image = np.zeros((100, 110), np.uint8)
            image[5:10, 5:10] = 160 + index
            image[25:35, 25:35] = 180 + index
            image[50:70, 60:80] = 220 + index
            image_path = root / f'{index}.png'
            cv2.imencode('.png', image)[1].tofile(image_path)
            annotation = root / f'{index}.txt'
            annotation.write_text('2 0.06818181818 0.075 0.04545454545 0.05\n'
                                  '0 0.27272727273 0.3 0.09090909091 0.1\n'
                                  '1 0.63636363636 0.6 0.18181818182 0.2\n')
            samples.append({'image': image_path.name, 'annotation': annotation.name,
                            'video_id': str(index), 'group_id': str(index), 'frame': 0,
                            'split': 'train' if index < 4 else 'validation'})
        manifest = root / 'manifest.json'
        manifest.write_text(json.dumps({'version': 1, 'exposure_note': 'Synthetic test only.', 'samples': samples}))
        config = root / 'config.json'
        config.write_text(json.dumps(asdict(SegmentationConfig(base_config()))))
        baseline = root / 'baseline.json'
        baseline.write_text(json.dumps(asdict(base_config())))
        return manifest, config, baseline

    def test_train_compare_and_annotation_free_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, config, baseline = self.fixture(root)
            originals = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
            self.assertEqual(main(['train', '--manifest', str(manifest), '--config', str(config),
                                   '--out', str(root/'training'), '--c', '1', '--gamma', '.1',
                                   '--folds', '2', '--seed', '42']), 0)
            self.assertEqual(main(['compare', '--manifest', str(manifest), '--config', str(config),
                                   '--baseline', str(baseline), '--model', str(root/'training'/'model'),
                                   '--split', 'validation', '--out', str(root/'comparison')]), 0)
            report = json.loads((root/'comparison'/'report.json').read_text())
            self.assertEqual(set(report['branches']), {'baseline', 'enhanced_area', 'enhanced_svm'})
            self.assertEqual(report['branches']['enhanced_svm']['by_video']['4']['frames'], 1)
            self.assertEqual(main(['inspect', '--image', str(root/'4.png'), '--config', str(config),
                                   '--model', str(root/'training'/'model'), '--out', str(root/'inspection')]), 0)
            self.assertTrue((root/'inspection'/'deteccoes.csv').is_file())
            self.assertTrue((root/'inspection'/'mask_final.png').is_file())
            for name, digest in originals.items():
                self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(), digest)

    def test_comparison_rejects_renamed_training_pixels(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, config, baseline = self.fixture(root)
            self.assertEqual(main(['train', '--manifest', str(manifest), '--config', str(config),
                                   '--out', str(root/'training'), '--c', '1', '--gamma', '.1',
                                   '--folds', '2', '--seed', '42']), 0)
            (root/'4.png').write_bytes((root/'0.png').read_bytes())
            self.assertEqual(main(['compare', '--manifest', str(manifest), '--config', str(config),
                                   '--baseline', str(baseline), '--model', str(root/'training'/'model'),
                                   '--split', 'validation', '--out', str(root/'comparison')]), 1)
            record = json.loads((root/'comparison'/'execution.json').read_text())
            self.assertEqual(record['status'], 'failed')
            self.assertIn('duplicates training pixels', record['error'])

    def test_inference_handles_empty_images_and_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _, config, _ = self.fixture(root)
            cv2.imencode('.png', np.zeros((8, 8), np.uint8))[1].tofile(root/'empty.png')
            command = ['inspect', '--image', str(root/'empty.png'), '--config', str(config), '--out', str(root/'output')]
            self.assertEqual(main(command), 0)
            record = (root/'output'/'execution.json').read_bytes()
            self.assertEqual(main(command), 1)
            self.assertEqual(record, (root/'output'/'execution.json').read_bytes())
            self.assertEqual(len((root/'output'/'deteccoes.csv').read_text(encoding='utf-8-sig').splitlines()), 1)

    def test_manifest_rejects_video_and_group_leakage_and_duplicate_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest, _, _ = self.fixture(root)
            original = json.loads(manifest.read_text())
            for field, value in [('group_id', '0'), ('video_id', '0')]:
                data = json.loads(json.dumps(original))
                data['samples'][-1][field] = value
                manifest.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    read_manifest(manifest)


if __name__ == '__main__':
    unittest.main()
