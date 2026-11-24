"""Task B contracts: Torchvision output -> project individual contract; no download, no GPU."""
import unittest

import numpy as np
import torch

from algoritmos.modernos import torchvision_common as common
from algoritmos.modernos.faster_rcnn import detector as frcnn
from algoritmos.modernos.ssdlite_mobilenet import detector as ssdlite


def output(boxes, scores, labels):
    return dict(boxes=torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                scores=torch.tensor(scores, dtype=torch.float32), labels=torch.tensor(labels, dtype=torch.int64))


class TranslationTests(unittest.TestCase):
    def test_foreground_becomes_individual_xywh(self):
        result = common.to_project_output(output([[10, 20, 30, 50]], [.9], [1]), 640, 480, cap=300)
        self.assertEqual(result['boxes'], [[10., 20., 20., 30.]])
        self.assertEqual(result['labels'], [0])
        self.assertEqual(result['label_semantics'], 'individual_only')
        self.assertAlmostEqual(result['scores'][0], .9, places=6)

    def test_background_label_is_never_reported(self):
        with self.assertRaises(ValueError):
            common.to_project_output(output([[10, 20, 30, 50]], [.9], [0]), 640, 480, cap=300)

    def test_unknown_coco_label_is_rejected(self):
        with self.assertRaises(ValueError):
            common.to_project_output(output([[10, 20, 30, 50]], [.9], [2]), 640, 480, cap=300)

    def test_empty_output_is_valid(self):
        result = common.to_project_output(output([], [], []), 640, 480, cap=300)
        self.assertEqual((result['boxes'], result['labels'], result['scores']), ([], [], []))
        self.assertFalse(result['at_detection_cap'])

    def test_box_outside_frame_is_clipped_and_degenerate_is_dropped(self):
        result = common.to_project_output(output([[-5, -5, 10, 10], [700, 10, 720, 30]], [.8, .7], [1, 1]), 640, 480, cap=300)
        self.assertEqual(result['boxes'], [[0., 0., 10., 10.]])
        self.assertEqual(result['dropped_outside_frame'], 1)

    def test_invalid_scores_or_boxes_are_rejected(self):
        for boxes, scores in [([[0, 0, 10, 10]], [float('nan')]), ([[0, 0, 10, 10]], [1.5]),
                              ([[0, 0, float('inf'), 10]], [.5]), ([[10, 0, 5, 10]], [.5])]:
            with self.assertRaises(ValueError):
                common.to_project_output(output(boxes, scores, [1]), 640, 480, cap=300)

    def test_duplicated_detection_is_rejected(self):
        with self.assertRaises(ValueError):
            common.to_project_output(output([[0, 0, 10, 10], [0, 0, 10, 10]], [.5, .5], [1, 1]), 640, 480, cap=300)

    def test_detection_cap_is_flagged(self):
        boxes = [[i, 0, i + 5, 5] for i in range(3)]
        self.assertTrue(common.to_project_output(output(boxes, [.9, .8, .7], [1] * 3), 640, 480, cap=3)['at_detection_cap'])

    def test_confidence_filter_is_inclusive_and_sorted(self):
        result = common.to_project_output(output([[0, 0, 5, 5], [10, 0, 15, 5], [20, 0, 25, 5]], [.3, .5, .2], [1, 1, 1]),
                                          640, 480, cap=300, confidence=.3)
        self.assertEqual(result['scores'], sorted(result['scores'], reverse=True))
        self.assertEqual(len(result['scores']), 2)


class ConfigurationTests(unittest.TestCase):
    def test_score_floor_is_below_the_confidence_grid(self):
        for module in (frcnn, ssdlite):
            self.assertLess(module.INFERENCE['score_floor'], .05)
            self.assertGreaterEqual(module.INFERENCE['detections_per_img'], 4 * 67)

    def test_structure_has_foreground_and_background(self):
        for module in (frcnn, ssdlite):
            model = module.build_model(pretrained=False)
            self.assertEqual(module.num_classes(model), 2)

    def test_inference_limits_reach_the_model(self):
        model = frcnn.build_model(pretrained=False)
        self.assertEqual(model.roi_heads.detections_per_img, frcnn.INFERENCE['detections_per_img'])
        self.assertEqual(model.roi_heads.score_thresh, frcnn.INFERENCE['score_floor'])
        model = ssdlite.build_model(pretrained=False)
        self.assertEqual(model.detections_per_img, ssdlite.INFERENCE['detections_per_img'])
        self.assertEqual(model.score_thresh, ssdlite.INFERENCE['score_floor'])


class ResizeRoundTripTests(unittest.TestCase):
    """Boxes go through the official internal resize and must return to 640x480 pixels."""

    def check(self, module, expected_size):
        model = module.build_model(pretrained=False).eval()
        image = torch.rand(3, 480, 640)
        boxes = torch.tensor([[100., 50., 120., 70.], [600., 440., 640., 480.]])
        images, targets = model.transform([image], [dict(boxes=boxes.clone(), labels=torch.ones(2, dtype=torch.int64))])
        self.assertEqual(tuple(images.image_sizes[0]), expected_size)
        self.assertFalse(torch.allclose(targets[0]['boxes'], boxes))
        restored = model.transform.postprocess([dict(boxes=targets[0]['boxes'])], images.image_sizes, [(480, 640)])
        np.testing.assert_allclose(restored[0]['boxes'].numpy(), boxes.numpy(), atol=1e-3)

    def test_faster_rcnn_internal_resize(self):
        self.check(frcnn, (800, 1066))

    def test_ssdlite_internal_resize(self):
        self.check(ssdlite, (320, 320))

    def test_predict_returns_original_frame_coordinates(self):
        for module in (frcnn, ssdlite):
            detector = module.Detector.from_model(module.build_model(pretrained=False), device='cpu')
            result = detector.predict(np.random.default_rng(0).integers(0, 255, (480, 640, 3), dtype=np.uint8), .0)
            for x, y, w, h in result['boxes']:
                self.assertTrue(0 <= x and 0 <= y and x + w <= 640 + 1e-3 and y + h <= 480 + 1e-3)
            self.assertTrue(all(label == 0 for label in result['labels']))


if __name__ == '__main__':
    unittest.main()
