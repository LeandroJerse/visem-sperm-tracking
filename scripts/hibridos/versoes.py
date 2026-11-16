"""Archive exact sources outside experiment outputs."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

ROOT = Path(__file__).resolve().parents[2]


def archive_sources(code, family, stage, stamp):
    result = {}
    for category, prefix in [('algoritmos','algoritmos/hibridos/historico'),('scripts','scripts/historico')]:
        path = ROOT/prefix/family/stage/stamp/'codigo.zip'
        path.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(path,'x',ZIP_DEFLATED) as archive:
            for name, expected in code.items():
                if not name.startswith(category+'/'):continue
                data=(ROOT/name).read_bytes()
                if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Source changed before archive: '+name)
                archive.writestr(name,data)
        with ZipFile(path) as archive:
            for name in archive.namelist():
                if hashlib.sha256(archive.read(name)).hexdigest()!=code[name]:raise ValueError('Archive mismatch')
        result[category]={'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    return result
