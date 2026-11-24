"""Faster R-CNN ResNet-50-FPN v2 (Torchvision) as a single-class individual detector.

Official architecture and internal transform (min_size 800, max_size 1333,
ImageNet mean/std). COCO head replaced by a 2-class predictor (background +
individual). Only post-processing limits differ from library defaults, so that
the score floor never removes candidates of the confidence grid and dense
frames (up to 67 annotated individuals) are not truncated by top-k.
"""
from pathlib import Path

import torch
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from algoritmos.modernos.torchvision_common import TorchvisionDetector, pretrained_state

PRETRAINED = Path(__file__).resolve().parent / 'pretreinados'
WEIGHTS = FasterRCNN_ResNet50_FPN_V2_Weights.COCO_V1
# Library defaults: box_score_thresh 0.05 (strict >), box_detections_per_img 100.
INFERENCE = dict(score_floor=.01, detections_per_img=300, nms_iou=.5)
ARCHITECTURE = dict(builder='fasterrcnn_resnet50_fpn_v2', min_size=800, max_size=1333,
                    trainable_backbone_layers=3, backbone_norm='BatchNorm2d (not frozen; official v2 builder)',
                    num_classes=2)


def build_model(pretrained: bool = True):
    """pretrained=True: official builder with COCO weights (cached in PRETRAINED, hash-checked),
    trainable_backbone_layers as the official default; then the class predictor is replaced."""
    kwargs = dict(box_score_thresh=INFERENCE['score_floor'], box_detections_per_img=INFERENCE['detections_per_img'],
                  box_nms_thresh=INFERENCE['nms_iou'])
    provenance = None
    if pretrained:
        provenance = pretrained_state(WEIGHTS, PRETRAINED)
        model = fasterrcnn_resnet50_fpn_v2(weights=WEIGHTS, trainable_backbone_layers=ARCHITECTURE['trainable_backbone_layers'],
                                           **kwargs)
    else:
        model = fasterrcnn_resnet50_fpn_v2(weights=None, weights_backbone=None, num_classes=91, **kwargs)
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, ARCHITECTURE['num_classes'])
    model.pretrained_provenance = provenance
    return model


def num_classes(model) -> int:
    return model.roi_heads.box_predictor.cls_score.out_features


class Detector(TorchvisionDetector):
    INFERENCE = INFERENCE

    def __init__(self, weights=None, device='cuda', model=None):
        if model is None:
            model = build_model(pretrained=False)
            checkpoint = torch.load(weights, map_location='cpu', weights_only=True)
            model.load_state_dict(checkpoint['model'])
        super().__init__(model, device)

    @classmethod
    def from_model(cls, model, device='cuda'):
        return cls(device=device, model=model)
