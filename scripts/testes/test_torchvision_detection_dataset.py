"""Synthetic contracts of the Torchvision training dataset (Task A); no GPU, no real data."""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
import torch

from scripts.modernos.torchvision_detection import dataset as ds


class TargetConversionTests(unittest.TestCase):
    def test_empty_annotation_gives_empty_target(self):
        target = ds.original_to_target([], 640, 480)
        self.assertEqual(tuple(target['boxes'].shape), (0, 4))
        self.assertEqual(tuple(target['labels'].shape), (0,))
        self.assertEqual(target['boxes'].dtype, torch.float32)
        self.assertEqual(target['labels'].dtype, torch.int64)

    def test_isolated_cluster_is_not_a_target(self):
        target = ds.original_to_target([[1, .5, .5, .1, .1]], 640, 480)
        self.assertEqual(len(target['boxes']), 0)

    def test_classes_zero_and_two_become_single_foreground(self):
        target = ds.original_to_target([[0, .5, .5, .1, .1], [2, .2, .2, .05, .05], [1, .7, .7, .1, .1]], 640, 480)
        self.assertEqual(target['labels'].tolist(), [1, 1])

    def test_boxes_are_xyxy_in_original_pixels(self):
        target = ds.original_to_target([[0, .5, .5, .1, .2]], 640, 480)
        np.testing.assert_allclose(target['boxes'].tolist(), [[288., 192., 352., 288.]], atol=1e-4)

    def test_box_touching_frame_limits_is_kept_inside(self):
        target = ds.original_to_target([[0, .05, .05, .1, .1], [2, .95, .95, .1, .1]], 640, 480)
        boxes = target['boxes']
        self.assertGreaterEqual(boxes.min().item(), 0.)
        self.assertLessEqual(boxes[:, 2].max().item(), 640.)
        self.assertLessEqual(boxes[:, 3].max().item(), 480.)

    def test_invalid_source_class_is_rejected(self):
        with self.assertRaises(ValueError):
            ds.original_to_target([[3, .5, .5, .1, .1]], 640, 480)


class PartitionTests(unittest.TestCase):
    def sample(self, participant, split):
        return dict(id=f'{participant}:0', participant=participant, split=split)

    def test_selection_and_final_participants_are_forbidden(self):
        for participant in ('13', '29', '52', '54', '14', '24', '38', '82'):
            with self.assertRaises(ValueError):
                ds.check_partition([self.sample(participant, 'train')], 'train')

    def test_validation_participant_cannot_enter_training(self):
        with self.assertRaises(ValueError):
            ds.check_partition([self.sample('12', 'validation')], 'train')

    def test_planned_participants_are_accepted(self):
        ds.check_partition([self.sample('11', 'train'), self.sample('60', 'train')], 'train')
        ds.check_partition([self.sample('30', 'validation')], 'validation')


class FlipTests(unittest.TestCase):
    def test_horizontal_flip_mirrors_pixels_and_boxes(self):
        image = torch.zeros(3, 4, 10)
        image[:, :, 0] = 1.
        target = dict(boxes=torch.tensor([[1., 0., 3., 2.]]), labels=torch.tensor([1]))
        flipped, new = ds.horizontal_flip(image, target)
        self.assertEqual(flipped[:, :, 9].sum().item(), 12.)
        self.assertEqual(new['boxes'].tolist(), [[7., 0., 9., 2.]])
        self.assertEqual(target['boxes'].tolist(), [[1., 0., 3., 2.]])

    def test_flip_of_empty_target_keeps_shape(self):
        target = dict(boxes=torch.zeros(0, 4), labels=torch.zeros(0, dtype=torch.int64))
        _, new = ds.horizontal_flip(torch.zeros(3, 4, 10), target)
        self.assertEqual(tuple(new['boxes'].shape), (0, 4))


class ImageTests(unittest.TestCase):
    def test_bgr_png_becomes_rgb_unit_tensor(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'x.png'
            image = np.zeros((2, 3, 3), np.uint8)
            image[..., 0] = 255  # blue in OpenCV BGR order
            cv2.imencode('.png', image)[1].tofile(path)
            tensor = ds.read_image(path)
        self.assertEqual(tuple(tensor.shape), (3, 2, 3))
        self.assertEqual(tensor[2].max().item(), 1.)
        self.assertEqual(tensor[0].max().item(), 0.)


class ManifestAuditTests(unittest.TestCase):
    def manifest(self, samples):
        return dict(samples=samples, counts={'train': 1, 'validation': 1})

    def test_audit_counts_and_participants(self):
        samples = [dict(id='11:0', participant='11', split='train', label_path='a', annotation_path='b'),
                   dict(id='12:0', participant='12', split='validation', label_path='c', annotation_path='d')]
        audit = ds.audit_samples(self.manifest(samples), expected={'train': 1, 'validation': 1})
        self.assertEqual(audit['counts'], {'train': 1, 'validation': 1})
        self.assertEqual(audit['participants']['train'], ['11'])

    def test_audit_rejects_count_difference(self):
        samples = [dict(id='11:0', participant='11', split='train', label_path='a', annotation_path='b')]
        with self.assertRaises(ValueError):
            ds.audit_samples(self.manifest(samples), expected={'train': 2, 'validation': 0})

    def test_audit_rejects_duplicate_ids(self):
        sample = dict(id='11:0', participant='11', split='train', label_path='a', annotation_path='b')
        with self.assertRaises(ValueError):
            ds.audit_samples(self.manifest([sample, dict(sample)]), expected={'train': 2})


if __name__ == '__main__':
    unittest.main()
