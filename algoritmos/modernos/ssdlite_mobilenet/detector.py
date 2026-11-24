"""SSDLite320 with MobileNetV3-Large backbone (Torchvision) as a single-class individual detector.

Official architecture and internal transform: fixed 320x320 resize (aspect ratio
not kept), mean/std 0.5. COCO classification head replaced by a 2-class head
(background + individual); the box regression head keeps COCO weights. The
official builder only keeps the full (non-reduced) MobileNet tail when weights
are given, so inference rebuilds from the cached COCO weights before loading
the trained state. Post-processing limits: score floor 0.01 (library 0.001),
top-k 300 and 300 detections per image (library defaults).
"""
from functools import partial
from pathlib import Path

import torch
from torch import nn
from torchvision.models.detection import SSDLite320_MobileNet_V3_Large_Weights, ssdlite320_mobilenet_v3_large
from torchvision.models.detection import _utils as det_utils
from torchvision.models.detection.ssdlite import SSDLiteClassificationHead

from algoritmos.modernos.torchvision_common import TorchvisionDetector, pretrained_state

PRETRAINED = Path(__file__).resolve().parent / 'pretreinados'
WEIGHTS = SSDLite320_MobileNet_V3_Large_Weights.COCO_V1
INFERENCE = dict(score_floor=.01, detections_per_img=300, topk_candidates=300, nms_iou=.55)
ARCHITECTURE = dict(builder='ssdlite320_mobilenet_v3_large', size=(320, 320), trainable_backbone_layers=6,
                    backbone_norm='BatchNorm2d eps=0.001 momentum=0.03 (official, trainable)', num_classes=2,
                    replaced='classification head only')


def build_model(pretrained: bool = True):
    kwargs = dict(score_thresh=INFERENCE['score_floor'], detections_per_img=INFERENCE['detections_per_img'],
                  topk_candidates=INFERENCE['topk_candidates'], nms_thresh=INFERENCE['nms_iou'])
    provenance = None
    if pretrained:
        provenance = pretrained_state(WEIGHTS, PRETRAINED)
        model = ssdlite320_mobilenet_v3_large(weights=WEIGHTS, trainable_backbone_layers=ARCHITECTURE['trainable_backbone_layers'],
                                              **kwargs)
    else:
        model = ssdlite320_mobilenet_v3_large(weights=None, weights_backbone=None, num_classes=91, **kwargs)
    in_channels = det_utils.retrieve_out_channels(model.backbone, ARCHITECTURE['size'])
    anchors = model.anchor_generator.num_anchors_per_location()
    norm_layer = partial(nn.BatchNorm2d, eps=0.001, momentum=0.03)
    model.head.classification_head = SSDLiteClassificationHead(in_channels, anchors, ARCHITECTURE['num_classes'], norm_layer)
    model.pretrained_provenance = provenance
    return model


def num_classes(model) -> int:
    return model.head.classification_head.num_columns


class Detector(TorchvisionDetector):
    INFERENCE = INFERENCE

    def __init__(self, weights=None, device='cuda', model=None):
        if model is None:
            model = build_model(pretrained=True)
            checkpoint = torch.load(weights, map_location='cpu', weights_only=True)
            model.load_state_dict(checkpoint['model'])
        super().__init__(model, device)

    @classmethod
    def from_model(cls, model, device='cuda'):
        return cls(device=device, model=model)
