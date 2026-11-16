"""One-time, reversible source relocation with byte-verified archives."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'analise/reorganizacao_codigo_20261005.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if RECORD.exists():
        raise FileExistsError('Migration already recorded; do not repeat.')
    sources = [p for folder in ('algoritmos', 'scripts', 'analise')
               for p in (ROOT / folder).rglob('*.py') if '__pycache__' not in p.parts]
    copies = list((ROOT / 'resultados').rglob('*.py'))
    archives = {
        'algorithm': ROOT / 'algoritmos/hibridos/historico/reorganizacao_20261005.zip',
        'script': ROOT / 'scripts/historico/reorganizacao_20261005.zip',
    }
    records = {}
    for kind, target in archives.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        subset = [p for p in sources + copies if
                  ('algoritmos' in p.relative_to(ROOT).parts) == (kind == 'algorithm')]
        with ZipFile(target, 'x', ZIP_DEFLATED) as archive:
            for path in subset:
                name = path.relative_to(ROOT).as_posix()
                data = path.read_bytes()
                archive.writestr(name, data)
                records[name] = {'sha256': sha(data), 'archive': target.relative_to(ROOT).as_posix(), 'member': name}
        with ZipFile(target) as archive:
            assert archive.testzip() is None
            for path in subset:
                name = path.relative_to(ROOT).as_posix()
                assert sha(archive.read(name)) == records[name]['sha256']
    mapping = {}
    for path in (ROOT / 'analise').rglob('*.py'):
        relative = path.relative_to(ROOT / 'analise')
        destination = ROOT / 'scripts/analise' / relative
        if relative.as_posix() == 'historico_hibridos/fusao_v2.py':
            destination = ROOT / 'algoritmos/hibridos/historico/fusao_v2.py'
        mapping[path.relative_to(ROOT).as_posix()] = destination.relative_to(ROOT).as_posix()
    # Archive first; only move/delete exact verified paths within the project.
    for old, new in mapping.items():
        source, target = ROOT / old, ROOT / new
        assert source.resolve().is_relative_to(ROOT) and target.resolve().is_relative_to(ROOT)
        if target.exists():
            raise FileExistsError(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
    for path in copies:
        assert path.resolve().is_relative_to(ROOT / 'resultados')
        assert sha(path.read_bytes()) == records[path.relative_to(ROOT).as_posix()]['sha256']
        path.unlink()
    for folder in ('scripts', 'algoritmos'):
        for path in (ROOT / folder).rglob('*.py'):
            if path == Path(__file__).resolve():
                continue
            original = path.read_text(encoding='utf-8-sig')
            value = original.replace('from analise.', 'from scripts.analise.').replace('from analise import', 'from scripts.analise import')
            value = value.replace('import analise.', 'import scripts.analise.')
            for old, new in mapping.items():
                value = value.replace(old, new)
            if path.relative_to(ROOT).as_posix() in mapping.values() and 'scripts/analise/' in path.as_posix():
                value = value.replace('.resolve().parents[1]', '.resolve().parents[2]')
            if value != original:
                path.write_text(value, encoding='utf-8', newline='\n')
    RECORD.write_text(json.dumps({'status': 'sources_relocated_validation_pending', 'archives': records,
                                'mapping': mapping, 'removed_result_source_copies': len(copies)},
                               indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Archived {len(records)} source files; relocated {len(mapping)} modules; removed {len(copies)} verified copies.')


if __name__ == '__main__':
    main()
