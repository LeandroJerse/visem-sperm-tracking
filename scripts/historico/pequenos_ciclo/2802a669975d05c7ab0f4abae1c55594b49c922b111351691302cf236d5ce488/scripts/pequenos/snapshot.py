"""Materialize immutable algorithm-only source snapshots for controls."""
import hashlib
import json
from pathlib import Path
from scripts.temporais.planos import ROOT, save
from scripts.temporais.frames import file_digest


def create_snapshot(provenance):
    hashes={k:v for k,v in provenance['hashes'].items() if k.startswith('algoritmos/')}
    sources={k:Path(provenance['archives'][k]) for k in hashes}
    for name in ('algoritmos/__init__.py',):
        sources[name]=ROOT/name;hashes[name]=file_digest(sources[name])
    identity=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
    root=ROOT/'algoritmos/hibridos/historico/controles_pequenos'/identity/'runtime'
    for name,h in hashes.items():
        if file_digest(sources[name])!=h:raise ValueError('archive mismatch')
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():
            if file_digest(target)!=h:raise ValueError('existing snapshot changed')
        else:target.write_bytes(sources[name].read_bytes())
    result=dict(root=str(root),identity=identity,hashes=hashes)
    save(root.parent/'manifesto.json',result)
    return result
