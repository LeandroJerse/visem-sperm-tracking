"""Prepare shared immutable archives sequentially before spawning panel workers."""
from scripts.pequenos.paineis.painel import INDEX,ROOT,read,file_digest,main


def prepare_archives():
    index=read(INDEX)
    for plan in index['plans'].values():
        for name,digest in plan['code'].items():
            source=ROOT/name
            if file_digest(source)!=digest:raise ValueError('planned code changed')
            prefix='algoritmos/hibridos/historico/paineis_pequenos' if name.startswith('algoritmos/') else 'scripts/historico/paineis_pequenos'
            target=ROOT/prefix/digest/name;target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():target.write_bytes(source.read_bytes())
            if file_digest(target)!=digest:raise ValueError('archive mismatch')


if __name__=='__main__':
    prepare_archives()
    main()
