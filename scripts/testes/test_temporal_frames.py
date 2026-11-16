"""Synthetic video and manifest contracts; never use the research dataset."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from scripts.temporais.frames import read_window, clear_cache, probe_video
from scripts.temporais.inventario import digest, validate_inventory, read_annotations


class FrameTests(unittest.TestCase):
    def setUp(self):
        temporary_root = Path(__file__).resolve().parents[2] / 'tmp'
        temporary_root.mkdir(exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(prefix='temporal-test-', dir=temporary_root)
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(clear_cache)
        self.root = Path(self.directory.name)
        self.video = self.root / 'video.mp4'
        writer = cv2.VideoWriter(str(self.video), cv2.VideoWriter_fourcc(*'mp4v'), 10, (64, 48))
        self.assertTrue(writer.isOpened())
        for index in range(12):
            frame = np.full((48, 64, 3), 15 * index, np.uint8)
            cv2.putText(frame, str(index), (3, 25), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 255), 1)
            writer.write(frame)
        writer.release()
        self.annotation = self.root / 'label.txt'
        self.annotation.write_text('0 0.5 0.5 0.2 0.2\n2 0.2 0.2 0.1 0.1\n', encoding='utf-8')
        self.sample = dict(id='11:0', participant='11', split='train', frame_index=0,
                           video_path=str(self.video), video_sha256=digest(self.video),
                           annotation_path=str(self.annotation), annotation_sha256=digest(self.annotation),
                           **probe_video(self.video))

    def test_windows_match_sequential_decode_including_backward_requests(self):
        capture = cv2.VideoCapture(str(self.video)); expected = []
        while True:
            ok, frame = capture.read()
            if not ok: break
            expected.append(frame)
        capture.release()
        before = digest(self.video)
        for target in [0, 6, 11, 2]:
            for k in [1, 3, 4, 5, 7, 9]:
                frames, local, indices = read_window({**self.sample, 'frame_index': target}, k)
                self.assertEqual(indices[local], target)
                self.assertEqual(len(set(indices)), k)
                for frame, index in zip(frames, indices):
                    np.testing.assert_array_equal(frame, expected[index])
                frames[0][:] = 0
        self.assertEqual(before, digest(self.video))

    def test_bad_video_hash_and_metadata(self):
        for changes in [dict(video_sha256='0'*64), dict(width=99), dict(fps=11), dict(frame_count=13), dict(frame_index=12)]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                read_window({**self.sample, **changes}, 3)

    def test_decode_failure_never_repeats_previous_frame(self):
        with patch('scripts.temporais.frames.decode_frame', return_value=(False, None)):
            with self.assertRaisesRegex(ValueError, 'decode'):
                read_window(self.sample, 3)

    def test_valid_manifest_and_empty_annotation(self):
        validate_inventory({'samples': [self.sample]})
        self.annotation.write_text('', encoding='utf-8')
        self.sample['annotation_sha256'] = digest(self.annotation)
        validate_inventory({'samples': [self.sample]})
        self.assertEqual(read_annotations(self.annotation), [])

    def test_manifest_rejects_duplicate_group_leak_and_hash(self):
        duplicate = copy.deepcopy(self.sample)
        for second in [duplicate, {**duplicate, 'id': '11:1', 'frame_index': 1, 'split': 'final'}]:
            with self.assertRaises(ValueError):
                validate_inventory({'samples': [self.sample, second]})
        with self.assertRaises(ValueError):
            validate_inventory({'samples': [{**self.sample, 'annotation_sha256': '0'*64}]})
        self.annotation.unlink()
        with self.assertRaises((ValueError, FileNotFoundError)):
            validate_inventory({'samples': [self.sample]})

    def test_bad_annotations(self):
        for text in ['4 .5 .5 .1 .1', '0 nan .5 .1 .1', '0 .5 .5 0 .1', '0 .5 .5 .1', '0 1 .5 .2 .2']:
            self.annotation.write_text(text, encoding='utf-8')
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_annotations(self.annotation)

    def test_saved_inventory_checks_sources_and_video_records(self):
        manifest = {'samples': [self.sample],
                    'sources': [{'path': str(self.annotation), 'sha256': '0'*64}]}
        with self.assertRaises(ValueError):
            validate_inventory(manifest)
        video = {key:value for key,value in self.sample.items() if key not in ('id','frame_index')}
        with self.assertRaises(ValueError):
            validate_inventory({'samples': [self.sample], 'videos': [{**video, 'video_sha256': '0'*64}]})
        with self.assertRaises(ValueError):
            validate_inventory({'samples': [self.sample], 'videos': [{**video, 'annotations': []}]})

    def test_approved_profile_requires_complete_participant_coverage(self):
        with self.assertRaisesRegex(ValueError, 'coverage'):
            validate_inventory({'profile': 'temporal_20261018', 'samples': [self.sample]})


if __name__ == '__main__':
    unittest.main()
