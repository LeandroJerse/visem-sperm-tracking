"""Verify explicitly recorded source relocation without relaxing hash checks."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / 'analise/reorganizacao_codigo_20261005.json'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_source(name, expected):
    name = str(name).replace('\\', '/')
    path = ROOT / name
    if path.is_file() and digest(path) == expected:
        return path
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    archived = record['archives'].get(name)
    if not archived or archived['sha256'] != expected:
        raise ValueError('Unregistered historical source: ' + name)
    with ZipFile(ROOT / archived['archive']) as archive:
        if hashlib.sha256(archive.read(archived['member'])).hexdigest() != expected:
            raise ValueError('Historical source archive changed: ' + name)
    target = ROOT / record['mapping'].get(name, name)
    registered = record.get('current_sources', {}).get(target.relative_to(ROOT).as_posix())
    if not registered or digest(target) != registered:
        raise ValueError('Current source differs from authorized relocation: ' + name)
    return target


def current_source_map(previous):
    paths = [verify_source(name, expected) for name, expected in previous.items()]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}
