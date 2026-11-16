"""Content-addressed source snapshots outside experimental result directories."""
import hashlib,json,platform,sys
from importlib.metadata import version
from pathlib import Path
from scripts.temporais.planos import ROOT,save
from scripts.temporais.frames import file_digest


def snapshot():
    folders=('algoritmos/temporal','algoritmos/classicos','algoritmos/hibridos','scripts/temporais','scripts/analise')
    paths=sorted(p for folder in folders for p in (ROOT/folder).glob('*.py'))
    hashes={p.relative_to(ROOT).as_posix():file_digest(p) for p in paths}
    identity=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    archives={}
    for path in paths:
        relative=path.relative_to(ROOT);kind=relative.parts[0]
        base=ROOT/('algoritmos/temporal/historico' if kind=='algoritmos' else 'scripts/historico/temporal')/identity
        target=base/Path(*relative.parts[1:]);target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():
            if file_digest(target)!=hashes[relative.as_posix()]:raise ValueError('source snapshot changed')
        else:target.write_bytes(path.read_bytes())
        archives[relative.as_posix()]=str(target)
    environment=dict(python=sys.version,platform=platform.platform(),packages={p:version(p) for p in ('numpy','scipy','scikit-learn','opencv-python','scikit-image','joblib','reportlab','imageio-ffmpeg')})
    result=dict(identity=identity,hashes=hashes,archives=archives,environment=environment)
    manifest=ROOT/'analise/versoes_temporais'/f'{identity}.json'
    if not manifest.exists():save(manifest,result)
    return result
