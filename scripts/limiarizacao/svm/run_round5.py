"""Compare cached configurations with identical explicit participant folds."""
from dataclasses import asdict
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

from algoritmos.classicos.limiarizacao_hibrida import SegmentationConfig
from algoritmos.classicos.svm_limiarizacao import save_model
from algoritmos.hibridos.svm_fixed_folds import fixed_splits, train_fixed_model
from scripts.limiarizacao.hibrido import read_cache, write_json, main as pipeline
from scripts.analise.relatorio_limiarizacao_svm import generate_report


def main():
    directory = Path(__file__).resolve().parent
    root = directory.parents[2]
    rounds = root/'resultados/frame-to-frame/limiarizacao_svm'
    output = rounds/'round5'
    manifest = directory/'manifest.json'
    partitions = [['11','23','36'], ['15','19','21','22','35','60']]
    sources = {'g3_a24_c5_f3':'round3', 'g3_a24_c5_f5':'round3',
               'g3_a24_c5_fr3':'round4', 'g3_a24_c5_fc5':'round4'}
    prepared = {}
    for name, origin in sources.items():
        config = SegmentationConfig.from_dict(json.loads((rounds/origin/f'{name}.json').read_text(encoding='utf-8')))
        cache = rounds/origin/name/'extraction'
        x,y,g,metadata = read_cache(cache,manifest,config)
        fixed_splits(y,g,partitions)
        prepared[name]=(config,cache,x,y,g,metadata)
    output.mkdir(parents=True,exist_ok=False)
    provenance = {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                  [Path(__file__),root/'algoritmos/hibridos/svm_fixed_folds.py',root/'scripts/analise/relatorio_limiarizacao_svm.py',manifest]}
    write_json(output/'plan.json', {'fold_protocol':'explicit_participants_v1','partitions':partitions,
        'rationale':'Reuse participant division seen in round0; verify class coverage for all candidates before fitting. No seed search.',
        'configurations':{k:asdict(v[0]) for k,v in prepared.items()},'sources':sources,
        'code_and_manifest_sha256':provenance,'svm':{'C':1,'gamma':.1},
        'scope':'Development comparison; held-out final data untouched. External split unchanged.'})
    summaries={}
    for name,(config,cache,x,y,g,metadata) in prepared.items():
        print(f'{name}: fixed-fold training',flush=True)
        folder=output/name/'training';folder.mkdir(parents=True)
        config_path=output/f'{name}.json';write_json(config_path,asdict(config))
        record={'status':'running','started_utc':datetime.now(timezone.utc).isoformat(),
                'cache':str(cache.relative_to(root)),
                'cache_metadata_sha256':hashlib.sha256((cache/'cache.json').read_bytes()).hexdigest(),
                'code_and_manifest_sha256':provenance}
        write_json(folder/'execution.json',record)
        try:
            model,report=train_fixed_model(x,y,g,config.fingerprint,partitions)
            model.train_groups=tuple(sorted({s['group_id'] for s in metadata['sources']}))
            report.update({k:metadata[k] for k in ['sources','exposure_note','assignment_counts','manifest_sha256','configuration','matched_by_group_class']})
            report['cache_metadata_sha256']=record['cache_metadata_sha256']
            save_model(model,report,folder/'model');write_json(folder/'report.json',report)
            record.update(status='completed',ended_utc=datetime.now(timezone.utc).isoformat())
            record['output_sha256']={p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file() and p.name!='execution.json'}
            write_json(folder/'execution.json',record)
        except Exception as error:
            record.update(status='failed',error=f'{type(error).__name__}: {error}')
            write_json(folder/'execution.json',record)
            raise
        print(f'{name}: validation',flush=True)
        if pipeline(['compare','--manifest',str(manifest),'--config',str(config_path),'--baseline',str(directory/'baseline.json'),
                     '--model',str(folder/'model'),'--split','validation','--out',str(output/name/'validation')]):
            raise RuntimeError(f'Validation failed: {name}')
        summaries[name]={'assignments':metadata['assignment_counts'],'training':report,
                         'validation':json.loads((output/name/'validation/report.json').read_text(encoding='utf-8'))}
        write_json(output/'progress.json',summaries)
    write_json(output/'report.json',summaries)
    print(f'PDF: {generate_report(output)}',flush=True)
    write_json(output/'completion.json',{'status':'completed','output_sha256':{
        p.relative_to(output).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in output.rglob('*') if p.is_file()}})


if __name__=='__main__':main()
