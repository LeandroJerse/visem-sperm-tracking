"""Authorized image cycle with a durable index and explicit phase boundaries."""
import argparse
from pathlib import Path
import cv2
from scripts.temporais.planos import ROOT,read,save,build_round_plan
from scripts.temporais.executar import run_round,preflight
from scripts.temporais.frames import file_digest

INDEX=ROOT/'resultados/ciclo_temporal_20261018.json'


def run_images(stop_round=3):
    cv2.setNumThreads(2)
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    references=read(ROOT/'analise/referencias_temporais_20261018.json')
    index=read(INDEX) if INDEX.exists() else dict(status='running_images',rounds={})
    samples=[s for s in inventory['samples'] if s['split']=='train']
    pilot=[min([s for s in samples if s['participant']==g],key=lambda s:s['frame_index']) for g in sorted({s['participant'] for s in samples})]
    for number in range(stop_round+1):
        for family in ('limiarizacao','blobs','watershed'):
            for variant in ('classico','hibrido'):
                key=f'{family}_{variant}';step=f'{key}/round{number}'
                if step in index['rounds']:continue
                previous=read(Path(index['rounds'][f'{key}/round{number-1}'])/'resumo.json') if number else {}
                plan=build_round_plan(number,family,variant,references[key]['reference'],previous)
                plan['samples']=pilot if number==0 else samples
                plan['sources']={str(ROOT/'analise/referencias_temporais_20261018.json'):file_digest(ROOT/'analise/referencias_temporais_20261018.json')}
                for s in plan['samples']:
                    for kind in ('video','annotation'):plan['sources'][s[kind+'_path']]=s[kind+'_sha256']
                location=ROOT/f'scripts/temporais/planos/{key}/round{number}.json'
                if location.exists():
                    if read(location)!=plan:raise ValueError('existing plan differs')
                else:save(location,plan)
                preflight(plan);batch=run_round(plan);index['rounds'][step]=str(batch);save(INDEX,index)
                print('DONE',step,str(batch),flush=True)
    index['status']=f'image_rounds_0_{stop_round}_computed';save(INDEX,index)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--stop-round',type=int,default=3,choices=range(4));args=parser.parse_args();run_images(args.stop_round)
