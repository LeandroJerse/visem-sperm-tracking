"""Correct classic-only report prose while preserving original artifacts."""
from pathlib import Path
import shutil
import pypdfium2 as pdfium
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest
from scripts.pequenos.registros import source_hashes
from .relatorio_pequenos_classicos import report_batch


def main():
    frozen=source_hashes();index=read(ROOT/'resultados/ciclo_pequenos_20261019.json')
    for key,directory in index['rounds'].items():
        if '_classico/round' not in key or key.endswith('/round0'):continue
        batch=Path(directory);manifest=batch/'revisao_texto_classico.json'
        if manifest.exists() and read(manifest)['status']=='complete':
            assert file_digest(batch/'relatorio.pdf')==read(manifest)['new_pdf_sha256']
            continue
        inputs={name:file_digest(batch/name) for name in ('plano.json','resumo.json','imagens/manifesto.json')}
        backup=batch/'documentacao_anterior'
        if not backup.exists():
            backup.mkdir()
            for name in ('relatorio.pdf','verificacao_pdf.json'):shutil.copy2(batch/name,backup/name)
            shutil.copytree(batch/'relatorios',backup/'relatorios')
            save(manifest,dict(status='prepared',reason='Classic reports must not claim SVM fitting or cut selection.',
                               old_pdf_sha256=file_digest(backup/'relatorio.pdf'),input_sha256=inputs))
        previous=read(manifest)
        assert previous['input_sha256']==inputs and file_digest(backup/'relatorio.pdf')==previous['old_pdf_sha256']
        report_batch(batch)
        document=pdfium.PdfDocument(str(batch/'relatorio.pdf'))
        text='\n'.join(page.get_textpage().get_text_range() for page in document)
        assert len(document)==6 and 'não há treinamento de SVM' in text
        assert 'Reajuste do SVM' not in text and 'rounds3/4 escolhem C/corte' not in text
        document.close()
        assert inputs=={name:file_digest(batch/name) for name in inputs}
        assert frozen==source_hashes()
        from scripts.testes.auditar_pequenos_rounds import contacts
        contacts(batch)
        previous.update(status='complete',new_pdf_sha256=file_digest(batch/'relatorio.pdf'),visual_review='pending')
        save(manifest,previous);print('REVISED',key,flush=True)


if __name__=='__main__':main()
