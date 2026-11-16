"""Two-class YOLO inference (normal, small) mapped back to original labels 0 and 2.

No annotations or script dependencies. Class-agnostic NMS avoids reporting the
same individual once per class, which would be a duplicate under the grouped metric.
"""
from algoritmos.modernos.yolo.detector import INFERENCE, xyxy_to_xywh

ORIGINAL_LABELS = {0: 0, 1: 2}


def original_labels(classes: list) -> list:
    """Map derived classes to original labels; unknown classes are rejected."""
    return [ORIGINAL_LABELS[int(c)] for c in classes]


class ClassDetector:
    def __init__(self, weights, device='0'):
        from ultralytics import YOLO
        self.model = YOLO(str(weights))
        if len(self.model.names) != 2:
            raise ValueError('expected trained two-class detector (normal, small)')
        self.device = device

    def predict(self, image, confidence=.25):
        result = self.model.predict(image, conf=confidence, **INFERENCE, agnostic_nms=True,
                                    device=self.device, verbose=False)[0]
        return dict(boxes=xyxy_to_xywh(result.boxes.xyxy.cpu().tolist()),
                    labels=original_labels(result.boxes.cls.cpu().tolist()),
                    scores=result.boxes.conf.cpu().tolist(), label_semantics='native_classes')
