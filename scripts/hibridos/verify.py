"""Independent on-disk integrity and evaluation audit for completed rounds."""
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from scripts.hibridos.experiment import OUT, read, write, digest, objects
from scripts.analise.avaliacao_individuos import avaliar, agregar
from scripts.limiarizacao.hibrido import load_sample


def verify():
    manifest=read(OUT/'round0/manifest.json')['sources'];annotation_map={};pixels={}
    for source in manifest:
        for key in ('image','annotation'):
            if digest(source[key])!=source[key+'_sha256']:raise ValueError('original source changed')
        previous=pixels.setdefault(source['pixels_sha256'],source['group_id'])
        if previous!=source['group_id']:raise ValueError('decoded image crosses participants')
        sample={**source,'image':Path(source['image']),'annotation':Path(source['annotation'])}
        _,annotations,_=load_sample(sample)
        annotation_map[(source['video_id'],source['frame'])]=annotations
    reports=[];cache_keys=set()
    for number in range(6):
        directory=OUT/f'round{number}';pdf=directory/'relatorio.pdf';summary=read(directory/'summary.json')
        provenance=read(directory/'relatorio_pdf.json')
        if digest(pdf)!=provenance['pdf_sha256'] or digest(directory/'summary.json')!=provenance['source_sha256']:
            raise ValueError('PDF provenance mismatch')
        checked=0
        for path in directory.rglob('predictions.json'):
            rows=read(path);evaluations=[]
            if len(rows)!=45:raise ValueError('validation panel changed')
            if {(r['video_id'],r['frame']) for r in rows} != {k for k in annotation_map if k[0] in ('12','30','47')}:
                raise ValueError('validation identities changed')
            for row in rows:
                recomputed=avaliar(annotation_map[(row['video_id'],row['frame'])],objects(np.array(row['boxes']).reshape(-1,4),row['labels']))
                if recomputed!=row['evaluation']:raise ValueError(f'evaluation mismatch: {path}')
                evaluations.append(recomputed);checked+=1
            result=read(path.with_name('summary.json'))
            if agregar(evaluations)!=result['aggregate']:raise ValueError('aggregate mismatch')
        reports.append({'round':number,'configurations':len(summary['results']),
                        'frame_evaluations_recomputed':checked,'pdf_pages':len(PdfReader(pdf).pages),
                        'pdf_sha256':digest(pdf)})
        cache_keys.update(r['cache_key'] for r in summary['results'] if 'cache_key' in r)
    cached_sources={}
    for key in cache_keys:
        cache=OUT/'cache'/key
        if digest(cache/'records.joblib')!=read(cache/'complete.json')['sha256']:
            raise ValueError('cached features changed')
        for source in read(cache/'signature.json')['sources']:
            identity=(source['image'],source['annotation'])
            if identity in cached_sources and source!=cached_sources[identity]:
                raise ValueError('source provenance differs across caches')
            cached_sources[identity]=source
    for source in cached_sources.values():
        for key in ('image','annotation'):
            if digest(source[key])!=source[key+'_sha']:raise ValueError('expanded training source changed')
        sample={**source,'image':Path(source['image']),'annotation':Path(source['annotation'])}
        _,_,provenance=load_sample(sample)
        previous=pixels.setdefault(provenance['pixels_sha256'],source['group_id'])
        if previous!=source['group_id']:raise ValueError('expanded training image crosses participants')
    for directory in sorted((OUT/'round5').iterdir()):
        if directory.is_dir() and (directory/'model.joblib').exists():
            from scripts.hibridos.predict import load_model
            load_model(directory)
    report={'status':'passed','original_files_checked':len(cached_sources)*2,'feature_caches_checked':len(cache_keys),'rounds':reports,
            'scope':'Integrity, participant separation, exact historical evaluation recomputation, PDF provenance and final models.'}
    write(OUT/'verification.json',report)
    print(report)


if __name__=='__main__':verify()
