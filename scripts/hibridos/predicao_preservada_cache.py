"""Reuse fold-local SVM scores across cuts; inference remains unchanged."""
import numpy as np
from algoritmos.hibridos import blobs_recuperacao as recovery
from algoritmos.hibridos.blobs_preservacao import combine
from algoritmos.hibridos.proposals import suppress


class PredictionCache:
    def __init__(self):self.base={};self.extra={};self.owners=[]

    def predict(self,base_record,record,model):
        bm=model['base'];key=(id(bm['acceptance']),id(base_record))
        if key not in self.base:
            self.owners.append(bm['acceptance']);self.base[key]=recovery.predict_record(base_record,bm)
        base=self.base[key]
        if model['config']['strategy']=='base':return base
        rm=model['recovery'];key=(id(rm['acceptance']),id(rm['classification']),id(record))
        if key not in self.extra:
            self.owners.extend([rm['acceptance'],rm['classification']]);mask=np.asarray(record['origin'])==1
            boxes=record['boxes'][mask];features=record['features'][mask,:rm['dimensions']]
            scores=rm['acceptance'].decision_function(features) if len(features) else np.empty(0)
            labels=rm['classification'].predict(features) if len(features) else np.empty(0,int)
            self.extra[key]=boxes,labels,scores
        boxes,labels,scores=self.extra[key];keep=(scores>=rm['config']['recovery_threshold'])&np.isin(labels,[0,2])
        boxes,labels,scores=boxes[keep],labels[keep],scores[keep]
        selected=suppress(boxes,scores,.5)
        # Original inference restores proposal order after NMS.
        selected=np.asarray(sorted(selected),int)
        return combine(base,(boxes[selected],labels[selected],scores[selected]))
