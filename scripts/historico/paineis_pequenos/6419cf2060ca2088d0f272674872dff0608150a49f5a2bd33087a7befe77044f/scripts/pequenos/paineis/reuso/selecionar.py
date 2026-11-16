"""Prepare the amended Blobs selection batch without touching the live index."""
import copy
from pathlib import Path
from scripts.pequenos.paineis.painel import INDEX,INVENTORY,ROOT,read,save,choose_candidate
from scripts.pequenos.paineis.reuso.executor import run_identical_panel


if __name__=='__main__':
    index=read(INDEX);key='blobs_classico';plan=copy.deepcopy(index['plans'][key])
    summary=read(Path(index['panels'][key+'/selection_images'])/'resumo.json')
    chosen=choose_candidate(summary['trials'],'selection_images')
    plan['conditions']=[c for c in plan['conditions'] if c['id'] in ('frozen','k1',chosen)]
    items=[v for v in read(INVENTORY)['videos'] if v['split']=='selection']
    batch=run_identical_panel(plan,items,'selection')
    save(ROOT/'analise/reuso_identico_blobs_20261020.json',
         dict(status='computed_pending_audit',batch=batch,
              reason='Exact duplicate native configuration; verified source hashes and temporal parameters.'))
    print('AMENDED PANEL DONE',batch,flush=True)
