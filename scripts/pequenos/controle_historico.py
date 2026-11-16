"""Run verified frozen algorithm sources in a separate Python process."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from importlib.metadata import version


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def verify_snapshot(snapshot):
    root=Path(snapshot['root']).resolve()
    if not snapshot.get('hashes'): raise ValueError('empty snapshot')
    for name,expected in snapshot['hashes'].items():
        path=(root/name).resolve()
        if not path.is_relative_to(root) or digest(path)!=expected:
            raise ValueError('historical source changed')
    return root


def verify_imports(root, modules=None):
    modules=sys.modules if modules is None else modules
    for name,module in tuple(modules.items()):
        if name=='algoritmos' or name.startswith('algoritmos.'):
            source=getattr(module,'__file__',None)
            paths=[source] if source is not None else list(getattr(module,'__path__',[]))
            if not paths or any(not Path(p).resolve().is_relative_to(root) for p in paths):
                raise ValueError('algorithm imported outside frozen runtime: '+name)


def verify_environment(environment):
    if environment['python']!=sys.version:raise ValueError('Python environment mismatch')
    for name,expected in environment['packages'].items():
        if version(name)!=expected:raise ValueError('package environment mismatch: '+name)


def validate_external_boxes(rows,shape):
    import numpy as np
    boxes=np.asarray(rows,float).reshape(-1,4)
    if not np.isfinite(boxes).all() or np.any(boxes[:,:2]<0) or np.any(boxes[:,2:]<=0) or np.any(boxes[:,:2]+boxes[:,2:]>np.array(shape[:2][::-1])+1e-9):
        raise ValueError('invalid external proposals')
    return boxes


def run_request(request):
    root=verify_snapshot(request['snapshot'])
    verify_environment(request['environment'])
    if any(k=='algoritmos' or k.startswith('algoritmos.') for k in sys.modules):
        raise ValueError('worker requires fresh process')
    sys.path.insert(0,str(root))
    import cv2
    import numpy as np
    import joblib
    from threadpoolctl import threadpool_limits
    from algoritmos.hibridos.comum import classic_result
    from algoritmos.hibridos import individuos_temporal as native
    from algoritmos.hibridos.features import describe
    cv2.setNumThreads(4)
    model=None
    if request.get('model'):
        spec=request['model']
        if digest(spec['model_file'])!=spec['model_sha256']:raise ValueError('model hash changed')
        model=joblib.load(spec['model_file'])
        if model['family']!=request['family'] or model['config']!=request['config']:
            raise ValueError('model family/config mismatch')
        for name,h in model['runtime_hashes'].items():
            if request['snapshot']['hashes'].get(name)!=h:raise ValueError('model source identity mismatch')
        for name,v in model['runtime_versions'].items():
            if version(name)!=v:raise ValueError('model environment mismatch')
    results=[]
    with threadpool_limits(limits=1):
        for item in request['images']:
            if digest(item['path'])!=item['sha256']:raise ValueError('prepared input changed')
            image=cv2.imdecode(np.fromfile(item['path'],np.uint8),cv2.IMREAD_COLOR)
            if image is None:raise ValueError('unreadable prepared input')
            if model is None:
                result=classic_result(image,request['config'],request['family'])
                boxes=np.array([[d.caixa.x,d.caixa.y,d.caixa.largura,d.caixa.altura] for d in result.deteccoes],float).reshape(-1,4)
                labels=np.array([d.classe for d in result.deteccoes],int)
                scores=None;semantics='native_classes'
                stages={'native_output':boxes.tolist(),'individual_output':boxes[np.isin(labels,[0,2])].tolist()}
            else:
                boxes=validate_external_boxes(item['boxes'],image.shape) if 'boxes' in item else native.proposals(image,model['config'],model['source_loader'])
                features=describe(image,boxes)
                scores=model['acceptance'].decision_function(features[:,:model['dimensions']]) if len(boxes) else np.empty(0)
                keep=scores>=model['threshold'];accepted=boxes[keep]
                assigned=model['classification'].predict(features[keep,:model['dimensions']]) if model['classification'] is not None and len(accepted) else np.zeros(len(accepted),int)
                stages={'proposals':boxes.tolist(),'accepted':accepted.tolist(),
                        'classified_individuals':accepted[np.isin(assigned,[0,2])].tolist()}
                boxes,labels,scores=native.predict_record(dict(boxes=boxes,features=features),model)
                stages['individual_output']=boxes[np.isin(labels,[0,2])].tolist()
                semantics=model['label_semantics']
            verify_imports(root)
            results.append(dict(id=item['id'],boxes=boxes.tolist(),labels=labels.tolist(),
                                scores=None if scores is None else scores.tolist(),
                                label_semantics=semantics,stages=stages))
    verify_snapshot(request['snapshot'])
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--request',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    request=json.loads(args.request.read_text(encoding='utf-8'))
    output=run_request(request)
    args.output.write_text(json.dumps(output,ensure_ascii=False,allow_nan=False),encoding='utf-8')
