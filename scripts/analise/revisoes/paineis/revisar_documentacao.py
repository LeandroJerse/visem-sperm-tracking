"""Correct explanatory PDF text without changing experimental inputs."""
import shutil
from pathlib import Path
from scripts.pequenos.paineis.painel import INDEX
from scripts.temporais.planos import read, save
from scripts.temporais.frames import file_digest
from scripts.analise.revisoes.paineis.relatorio_corrigido import report
from scripts.testes.auditar_pequenos_rounds import contacts


def revise(batch):
    marker = batch / 'revisao_documental.json'
    if marker.exists():
        record = read(marker)
        assert file_digest(batch / 'relatorio.pdf') == record['new_pdf_sha256']
        return
    inputs = {name: file_digest(batch / name) for name in
              ('plano.json', 'resumo.json', 'imagens/manifesto.json')}
    backup = batch / 'documentacao_anterior'
    backup.mkdir(exist_ok=True)
    for name in ('relatorio.pdf', 'verificacao_pdf.json'):
        target = backup / name
        if not target.exists():
            shutil.copy2(batch / name, target)
    if not (backup / 'relatorios').exists():
        shutil.copytree(batch / 'relatorios', backup / 'relatorios')
    old_hash = file_digest(backup / 'relatorio.pdf')
    report(batch)
    assert all(file_digest(batch / name) == digest for name, digest in inputs.items())
    assert read(batch / 'verificacao_pdf.json')['pages'] == 6
    contacts(batch)
    save(marker, dict(reason='Distinguir clássicos sem SVM e esclarecer replay de vídeo.',
                     old_pdf_sha256=old_hash, new_pdf_sha256=file_digest(batch / 'relatorio.pdf'),
                     unchanged_inputs=inputs, new_inference=False, new_training=False))


if __name__ == '__main__':
    for key, directory in read(INDEX)['panels'].items():
        revise(Path(directory))
        print('DOCUMENTATION', key, flush=True)
