"""One-time audited correction of report-only review findings; no model fitting."""
import shutil
import joblib
from scripts.hibridos.experiment import OUT, read, write, summarize, digest
from scripts.hibridos.run_rounds import fuse_rows


def repair():
    directory=OUT/'round4';history=directory/'revisao_relatorio'
    history.mkdir(exist_ok=False)
    summary=read(directory/'summary.json')
    shutil.copy2(directory/'summary.json',history/'summary_original.json')
    winners=summary['winners']
    predictions={f:read(directory/f/item['variant']/'predictions.json') for f,item in winners.items()}
    oof={f:read(directory/f/item['variant']/'oof_predictions.json') for f,item in winners.items()}
    previous=read(OUT/'round3/summary.json')['winners']
    records=joblib.load(OUT/'cache'/next(iter(previous.values()))['cache_key']/'records.joblib')
    fusion_winner=None
    for item in summary['results']:
        if item.get('variant')=='without_rejection':
            item.pop('cv',None)
            write(directory/item['family']/'without_rejection/summary.json',item)
        if item['family']=='fusao':
            target=directory/'fusao'/item['id']
            old=read(target/'predictions.json')
            rows=fuse_rows(predictions,[r for r in records if r['split']=='validation'],
                           item['priorities'],item['minimum_support'],item['nms'])
            for a,b in zip(old,rows):
                for key in ('boxes','labels','evaluation'):
                    if a[key]!=b[key]:raise ValueError('report repair changed detections')
            internal=fuse_rows(oof,[r for r in records if r['split']=='train'],
                               item['priorities'],item['minimum_support'],item['nms'])
            item.update(summarize(rows));item['cv']=summarize(internal)
            item['timing_scope']='Soma dos tempos registrados dos três modelos + combinação medida; não é execução única cronometrada.'
            write(target/'predictions.json',rows);write(target/'summary.json',item)
            if fusion_winner is None or item['cv']['aggregate']['por_grupo']['individuos']['f1']>fusion_winner['cv']['aggregate']['por_grupo']['individuos']['f1']:
                fusion_winner=item
    write(directory/'fusion_winner.json',fusion_winner)
    write(directory/'summary.json',summary)
    write(history/'correction.json',{'changes':['Removed unmeasured OOF score from no-rejection ablation',
          'Recomputed fusion timings from saved source timings and measured merge overhead'],
          'models_retrained':False,'detections_unchanged':True,'source_backup_sha256':digest(history/'summary_original.json')})


if __name__=='__main__':repair()
