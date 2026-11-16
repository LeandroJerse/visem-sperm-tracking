"""Audit saved round-zero outputs and correct binary-only audit metadata."""
import html
import shutil
from pathlib import Path
import cv2
import numpy as np
from scripts.temporais.planos import ROOT,read,save
from scripts.temporais.frames import file_digest
from scripts.temporais.executar import annotations
from scripts.pequenos.planos import validate_plan
from scripts.pequenos.diagnostico import case_audit
from scripts.analise.avaliacao_temporal import evaluate_predictions


def main():
    index_path=ROOT/'resultados/ciclo_pequenos_20261019.json'
    index=read(index_path)
    if len(index['rounds'])!=6:raise ValueError('six completed tracks required')
    checks=[];table=[]
    for key,directory in index['rounds'].items():
        batch=Path(directory);plan=read(batch/'plano.json');validate_plan(plan)
        report=read(batch/'verificacao_pdf.json')
        assert report['pages']==5 and file_digest(batch/'relatorio.pdf')==report['pdf_sha256']
        for path,digest in report['input_sha256'].items():assert file_digest(batch/path)==digest
        trials=read(batch/'resumo.json')['trials'];corrections=[]
        inventory={s['id']:annotations(s) for s in plan['samples']}
        for trial in trials:
            path=batch/f"predicoes_{trial['id']}.json";rows=read(path)
            assert len(rows)==133 and {r['id'] for r in rows}==set(inventory)
            before=file_digest(path);changed=False
            for row in rows:
                assert row['annotations']==inventory[row['id']]
                expected=case_audit(row['annotations'],row['stages'],row['boxes'],row['labels'],row['label_semantics'])
                if expected!=row['case_audit']:
                    assert row['label_semantics']=='individual_only'
                    row['case_audit']=expected;changed=True
            if changed:
                backup=batch/'auditoria_pre_correcao'/path.name
                backup.parent.mkdir(exist_ok=True)
                if backup.exists():assert file_digest(backup)==before
                else:shutil.copy2(path,backup)
                save(path,rows)
                corrections.append(dict(path=path.name,before_sha256=before,after_sha256=file_digest(path),
                                        backup=str(backup),reason='Binary detector has no subtype classification; predictions unchanged.'))
            assert evaluate_predictions(rows,inventory)==trial['summary']
            aggregate=trial['summary']['aggregate'];small=aggregate['cobertura_por_classe']['2']
            assert small['anotacoes']==93 and aggregate['cobertura_por_classe']['0']['anotacoes']==2872
            table.append(dict(track=key,condition=trial['id'],f1=aggregate['por_grupo']['individuos']['f1'],
                              small_localized=small['localizadas'],small_annotations=93,stages=trial['stages'],
                              predictions_sha256=file_digest(path)))
        cards=read(batch/'imagens/manifesto.json');assert len(cards)==133*len(trials)
        for card in cards:
            image=cv2.imdecode(np.fromfile(batch/'imagens'/card['src'],np.uint8),cv2.IMREAD_COLOR)
            assert image is not None and image.shape[:2]==(516,1280)
        if corrections:
            save(batch/'correcao_auditoria_binaria.json',dict(corrections=corrections,
                 implementation_sha256=file_digest(ROOT/'scripts/pequenos/diagnostico.py'),
                 predictions_changed=False,metrics_changed=False,training_repeated=False))
        checks.append(dict(track=key,samples=133,conditions=len(trials),images=len(cards),pdf_pages=5,
                           source_data_verified=True,metrics_recomputed=True,case_audit_verified=True))
    assert sum(c['images'] for c in checks)==1197
    save(ROOT/'analise/auditoria_pequenos_round0_20261019.json',dict(status='structurally_verified_visual_pending',
         checks=checks,results=table,fits=0,metric='grouped_individuals_0_2_iou_0.5',
         scope='development_frozen_full_fit_diagnostic_NOT_OOF',
         bounded_equivalence=read(ROOT/'analise/verificacao_pequenos_controles.json')))
    page=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Pequenos — round0</title>',
          '<style>body{font:17px system-ui;max-width:1100px;margin:32px auto;color:#163947}td,th{padding:12px;border-bottom:1px solid #ccd}a{color:#006878}</style>',
          '<h1>Pequenos: round0</h1><p>Seis linhas independentes. Controles congelados no desenvolvimento; não OOF. Nenhum treinamento novo. F1 de localização 0+2, IoU ≥ 0,50.</p>',
          '<table><tr><th>Linha</th><th>Condição</th><th>F1 0+2</th><th>Pequenos localizados</th><th>Resultados</th></tr>']
    for row in table:
        relative=Path(index['rounds'][row['track']]).relative_to(ROOT/'resultados').as_posix()
        page.append(f"<tr><td>{html.escape(row['track'])}</td><td>{html.escape(row['condition'])}</td><td>{row['f1']:.4f}</td><td>{row['small_localized']}/93</td><td><a href='{relative}/relatorio.pdf'>PDF</a> · <a href='{relative}/imagens/index.html'>Imagens</a></td></tr>")
    page.append('</table><p>Os controles não são melhorias novas. Rounds1–5, seleção e vídeos deste ciclo ainda não executados. A interação dos filtros da galeria requer conferência no navegador.</p></html>')
    (ROOT/'resultados/ciclo_pequenos_20261019.html').write_text('\n'.join(page),encoding='utf-8')
    print('AUDITED',len(checks),'tracks',sum(c['images'] for c in checks),'images')


if __name__=='__main__':main()
