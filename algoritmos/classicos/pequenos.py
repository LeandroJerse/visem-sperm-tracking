"""Independent spatial proposal branches for the approved small-object cycle."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, label, find_objects
from skimage.feature import blob_log, blob_dog, peak_local_max
from skimage.segmentation import watershed


def profiles(family):
    if family=='limiarizacao':
        return [dict(method='otsu',min_area=a) for a in (4,8)]+[dict(method='adaptive',window=w,offset=-3,min_area=4) for w in (15,31)]+[dict(method='tophat',window=w,min_area=4) for w in (11,21)]
    if family=='blobs':
        return [dict(method=m,sigma_min=a,sigma_max=b,response=t) for m in ('log','dog') for a,b,t in ((.7,2.8,.02),(.7,2.8,.04),(1.,4.,.02))]
    if family=='watershed':
        return [dict(method=m,distance=d,window=31,offset=-3,min_area=4) for m in ('otsu','adaptive') for d in (2,4,6)]
    raise ValueError('unknown family')


def recover_boxes(boxes,image_shape,scale):
    boxes=np.asarray(boxes,float).reshape(-1,4)
    if not np.isfinite(boxes).all() or np.any(boxes[:,2:]<=0) or not np.isfinite(scale) or scale<=0:
        raise ValueError('invalid box geometry')
    result=boxes.copy();result[:,:2]+=result[:,2:]*(1-scale)/2;result[:,2:]*=scale
    end=np.minimum(result[:,:2]+result[:,2:],np.array(image_shape[:2][::-1]))
    result[:,:2]=np.maximum(result[:,:2],0);result[:,2:]=end-result[:,:2]
    if np.any(result[:,2:]<=0):raise ValueError('box outside image')
    return result


def merge_proposals(legacy,additional,limit=2048):
    rows=np.concatenate([np.asarray(legacy,float).reshape(-1,4),np.asarray(additional,float).reshape(-1,4)])
    seen=set();keep=[]
    for row in rows:
        key=tuple(row)
        if key not in seen:seen.add(key);keep.append(row)
    if len(keep)>limit:raise ValueError('candidate budget exceeded; no truncation permitted')
    return np.asarray(keep,float).reshape(-1,4)


def generate_proposals(image,family,config):
    if config not in profiles(family):raise ValueError('configuration outside approved profiles')
    if image.dtype!=np.uint8 or image.ndim not in (2,3) or not image.size:raise ValueError('invalid image')
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY) if image.ndim==3 else image
    if gray.max()==gray.min():return dict(boxes=np.empty((0,4)),areas=np.empty(0),source_ids=[])
    method=config['method'];boxes=[];areas=[]
    if family=='blobs':
        kwargs=dict(min_sigma=config['sigma_min'],max_sigma=config['sigma_max'],threshold=config['response'],overlap=.5,exclude_border=False)
        found=blob_log(gray.astype(float)/255,num_sigma=5,**kwargs) if method=='log' else blob_dog(gray.astype(float)/255,sigma_ratio=1.4,**kwargs)
        for y,x,sigma in found:
            radius=np.sqrt(2)*sigma
            boxes.append([x-radius,y-radius,2*radius,2*radius]);areas.append(np.pi*radius**2)
    else:
        source=gray
        if method=='tophat':
            w=config['window'];source=cv2.morphologyEx(gray,cv2.MORPH_TOPHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,w)))
        mask=cv2.adaptiveThreshold(source,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,config['window'],config['offset']) if method=='adaptive' else cv2.threshold(source,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
        if family=='watershed':
            distance=distance_transform_edt(mask>0)
            peaks=peak_local_max(distance,min_distance=config['distance'],labels=(mask>0).astype(np.uint8),exclude_border=False)
            markers=np.zeros_like(mask,np.int32)
            for i,(y,x) in enumerate(peaks):markers[y,x]=i+1
            regions=watershed(-distance,markers,mask=mask>0,connectivity=np.ones((3,3))) if len(peaks) else np.zeros_like(mask,np.int32)
        else:regions=label(mask>0,structure=np.ones((3,3)))[0]
        for i,slices in enumerate(find_objects(regions),1):
            if slices is None:continue
            area=int(np.count_nonzero(regions[slices]==i))
            if area<config['min_area']:continue
            ys,xs=slices
            boxes.append([xs.start,ys.start,xs.stop-xs.start,ys.stop-ys.start]);areas.append(area)
    result=recover_boxes(boxes,gray.shape,1)
    if len(result)>2048:raise ValueError('candidate budget exceeded')
    return dict(boxes=result,areas=np.asarray(areas,float),source_ids=[method]*len(result))
