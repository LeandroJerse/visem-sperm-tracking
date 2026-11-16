"""Single-class YOLO inference; no annotations or script dependencies."""
import math

INFERENCE=dict(imgsz=1024,iou=.70,max_det=1000)


def xyxy_to_xywh(boxes):
    output=[]
    for x1,y1,x2,y2 in boxes:
        if not all(math.isfinite(float(v)) for v in (x1,y1,x2,y2)) or x2<=x1 or y2<=y1:
            raise ValueError('invalid predicted box')
        output.append([float(x1),float(y1),float(x2-x1),float(y2-y1)])
    return output


class Detector:
    def __init__(self, weights, device='0'):
        from ultralytics import YOLO
        self.model=YOLO(str(weights))
        if len(self.model.names)!=1:
            raise ValueError('expected trained single-class individual detector')
        self.device=device

    def predict(self, image, confidence=.25):
        result=self.model.predict(image,conf=confidence,**INFERENCE,device=self.device,verbose=False)[0]
        return dict(boxes=xyxy_to_xywh(result.boxes.xyxy.cpu().tolist()),
                    labels=[0]*len(result.boxes),scores=result.boxes.conf.cpu().tolist(),
                    label_semantics='individual_only')
