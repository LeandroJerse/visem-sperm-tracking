"""Audit every saved OOF contrast and external summary without retraining."""
import itertools
import json
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from scripts.hibridos.rounds_limiarizacao import latest, read, evidence_rows, context
from scripts.hibridos.executar_rodada import ROOT, digest, save
from scripts.hibridos.plano_limiarizacao import choose
from algoritmos.hibridos.treinamento import summarize
from algoritmos.hibridos import limiarizacao


def paired_interval(current,reference):
    """Enumerate the 3^3 paired participant resamples; descriptive only."""
    videos=sorted(current['by_video']);deltas=[]
    for sample in itertools.product(videos,repeat=len(videos)):
        values=[]
        for result in (current,reference):
            counts={k:sum(result['by_video'][v]['por_grupo']['individuos'][k] for v in sample) for k in ('tp','fp','fn')}
            values.append(2*counts['tp']/(2*counts['tp']+counts['fp']+counts['fn']))
        deltas.append(values[0]-values[1])
    return {'descriptive_percentile_95':np.quantile(deltas,[.025,.975]).tolist(),'resamples':len(deltas),'unit':'participant','independent_test':False}


def audit():
    context();output=[];base=read(latest(0)/'resumo.json')
    reference=next(r for r in base['results'] if r['id']=='s099')
    expected_groups={'11','15','19','21','22','23','35','36','60'}
    for number in range(1,6):
        directory=latest(number);data=read(directory/'resumo.json');plan=read(directory/'plano.json')
        assert choose(data['candidates'])['id']==data['selected']['id']
        checked=0
        for row in data['candidates']:
            frames=read(directory/f"predicoes_oof_{row['id']}.json")
            assert len(frames)==133
            assert len({(r['video_id'],r['frame']) for r in frames})==133
            assert summarize(evidence_rows(frames))==row['oof']
            for fold in row['folds']:
                assert not set(fold['train'])&set(fold['validation'])
                assert set(fold['train'])|set(fold['validation'])==expected_groups
            checked+=len(frames)
        external=read(directory/'predicoes_SVM.json');assert len(external)==45
        assert summarize(evidence_rows(external))['aggregate']==data['external']['aggregate']
        limiarizacao.load_model(ROOT/data['model'])
        for path,value in plan['sources'].items():assert digest(path)==value
        from algoritmos.hibridos.proveniencia import verify_source
        for path,value in plan['code'].items():
            if path in ('analise/relatorio_rounds_limiarizacao.py', 'scripts/analise/relatorio_rounds_limiarizacao.py') and (directory/'revisao_relatorio.json').exists():
                revision=read(directory/'revisao_relatorio.json')
                verify_source(revision['previous_source'], value)
                verify_source(path, revision['current_source_sha256'])
            else:verify_source(path,value)
        pages=PdfReader(directory/'relatorio.pdf').pages
        assert all(len(p.extract_text())>100 for p in pages)
        assert 'F1' in pages[0].extract_text()
        if number==5:assert external==read(latest(4)/'predicoes_SVM.json')
        output.append({'round':number,'directory':str(directory.relative_to(ROOT)),'oof_evaluations_recomputed':checked,
            'external_evaluations_recomputed':45,'selected':data['selected']['id'],
            'oof':data['selected']['oof']['aggregate']['por_grupo']['individuos'],
            'external':data['external']['aggregate']['por_grupo']['individuos'],
            'small':data['external']['aggregate']['cobertura_por_classe']['2'],
            'descriptive_uncertainty_vs_s099':paired_interval(data['external'],reference),
            'pdf_pages':len(pages),'pdf_visual_review':'pending',
            'file_hashes':{p.name:digest(p) for p in directory.iterdir() if p.is_file()}})
    save(ROOT/'analise/verificacao_rounds_limiarizacao_hibrida.json',output)
    print(json.dumps([{k:v for k,v in r.items() if k!='file_hashes'} for r in output],indent=2))


if __name__=='__main__':audit()
