"""Candidate blobs implementation; image-only independent scale-space proposals.

The established blobs entry point and its frozen models remain untouched.
"""
import cv2
import numpy as np
from skimage.feature import blob_dog, blob_log
from . import comum
from .proposals import gray
from .features import describe
from .learning import predict_record


def validate(config):
    comum.validate_family(config, 'blobs')
    if config['backend'] not in ('simpleblob', 'dog', 'log'):
        raise ValueError('unknown backend')
    if config['polarity'] not in ('bright', 'dark') or config['preprocess'] not in ('none','clahe','background'):
        raise ValueError('invalid image preprocessing')
    for key in ('sigma_min','sigma_max','response','scale'):
        if not np.isfinite(config[key]) or config[key] <= 0:
            raise ValueError('expected positive finite '+key)
    if config['sigma_max'] < config['sigma_min'] or not np.isfinite(config['margin']) or config['margin'] < 0:
        raise ValueError('invalid geometry')
    if type(config['max_candidates']) is not int or config['max_candidates'] < 1:
        raise ValueError('invalid candidate budget')


def propose(image, config):
    validate(config)
    source = gray(image)
    empty = np.empty((0,4),float)
    if not source.size or source.max() == source.min():
        return empty, {'unlimited_boxes':empty, 'generated':0, 'capped':0}
    processed = source.copy()
    if config['preprocess'] == 'clahe':
        processed = cv2.createCLAHE(clipLimit=2.,tileGridSize=(8,8)).apply(processed)
    elif config['preprocess'] == 'background':
        background = cv2.GaussianBlur(processed.astype(np.float32),(0,0),15)
        processed = np.uint8(np.clip(processed.astype(float)-background+128,0,255))
    if config['polarity'] == 'dark':
        processed = 255-processed
    if config['backend'] == 'simpleblob':
        p = cv2.SimpleBlobDetector_Params()
        p.minThreshold=10; p.maxThreshold=245; p.thresholdStep=10
        p.minRepeatability=config.get('repeatability',2); p.minDistBetweenBlobs=3
        p.filterByColor=True; p.blobColor=255
        p.filterByArea=True; p.minArea=4; p.maxArea=500
        p.filterByCircularity=False; p.filterByConvexity=False; p.filterByInertia=False
        points = cv2.SimpleBlobDetector_create(p).detect(processed)
        centers = np.array([[p.pt[0],p.pt[1]] for p in points],float).reshape(-1,2)
        sizes = np.array([p.size for p in points],float)
    else:
        function = blob_log if config['backend']=='log' else blob_dog
        arguments = dict(min_sigma=config['sigma_min'],max_sigma=config['sigma_max'],threshold=config['response'],overlap=.5,exclude_border=False)
        arguments.update(num_sigma=8) if config['backend']=='log' else arguments.update(sigma_ratio=1.4)
        detected = function(processed.astype(float)/255,**arguments)
        centers = detected[:,[1,0]]
        sizes = 2*np.sqrt(2)*detected[:,2]
    if not len(centers):
        return empty, {'unlimited_boxes':empty, 'generated':0, 'capped':0}
    sizes = sizes*config['scale']+2*config['margin']
    lower = np.maximum(np.floor(centers-sizes[:,None]/2),0)
    upper = np.minimum(np.ceil(centers+sizes[:,None]/2),(source.shape[1],source.shape[0]))
    boxes = np.column_stack((lower,upper-lower))
    keep = (boxes[:,2:]>0).all(axis=1)
    boxes,centers=boxes[keep],centers[keep]
    _,indices=np.unique(boxes,axis=0,return_index=True)
    indices=np.sort(indices);boxes,centers=boxes[indices],centers[indices]
    # A fixed image-only budget, never a ranking by overlap with annotations.
    local = cv2.GaussianBlur(processed.astype(float),(0,0),5)
    pixels = np.clip(np.rint(centers).astype(int),(0,0),(source.shape[1]-1,source.shape[0]-1))
    score = np.abs(processed[pixels[:,1],pixels[:,0]].astype(float)-local[pixels[:,1],pixels[:,0]])
    order = np.argsort(-score,kind='stable')[:config['max_candidates']]
    return boxes[order], {'unlimited_boxes':boxes,'generated':len(boxes),'capped':max(0,len(boxes)-len(order))}


def generate_candidates(image, config):
    return propose(image,config)[0]


def train(records, options, config, threshold):
    return comum.train(records,options,config,threshold,'blobs')


def load_model(directory):
    return comum.load_model(directory,'blobs')


def predict(image, model):
    boxes=generate_candidates(image,model['config'])
    return predict_record({'boxes':boxes,'features':describe(image,boxes)},model,model['threshold'])
