"""Verify saved predictions against independently reloaded hybrid models."""
import importlib
import json
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from scripts.limiarizacao.hibrido import read_manifest, load_sample
from scripts.hibridos.executar_rodada import ROOT, MANIFEST, digest, save


def audit():
    _,samples=read_manifest(MANIFEST)
    output=[]
    for family in ('limiarizacao','blobs','watershed'):
        batches=sorted((ROOT/f'resultados/frame-to-frame/{family}_hibrido/round0').glob('batch__*/resumo.json'))
        directory=batches[-1].parent
        status=json.loads((directory/'execucao.json').read_text(encoding='utf-8'))
        plan=json.loads((directory/'plano.json').read_text(encoding='utf-8'))
        for path,expected in plan['sources'].items():
            assert digest(path)==expected,path
        module=importlib.import_module('algoritmos.hibridos.'+family)
        model=module.load_model(ROOT/status['model'])
        stored=json.loads((directory/'predicoes_SVM.json').read_text(encoding='utf-8'))
        by_key={(r['video_id'],r['frame']):r for r in stored}
        count=0
        for sample in samples:
            if sample['split']!='validation':continue
            image,_,_=load_sample(sample)
            boxes,labels,_=module.predict(image,model)
            row=by_key[(sample['video_id'],sample['frame'])]
            np.testing.assert_array_equal(boxes,np.array(row['boxes']).reshape(-1,4))
            np.testing.assert_array_equal(labels,row['labels']);count+=1
        pdf=PdfReader(directory/'relatorio.pdf')
        assert len(pdf.pages)==3
        assert 'F1' in pdf.pages[0].extract_text()
        assert not list(directory.rglob('*.py'))
        output.append({'family':family,'batch':str(directory.relative_to(ROOT)),
            'reproduced_frames':count,'original_files_unchanged':len(plan['sources']),
            'pdf_pages':len(pdf.pages),'source_code_in_results':False,
            'files':{str(p.relative_to(directory)):digest(p) for p in directory.iterdir() if p.is_file()}})
    save(ROOT/'analise/verificacao_round0_hibridos.json',output)
    print(json.dumps([{k:v for k,v in r.items() if k!='files'} for r in output],indent=2))


if __name__=='__main__':audit()
