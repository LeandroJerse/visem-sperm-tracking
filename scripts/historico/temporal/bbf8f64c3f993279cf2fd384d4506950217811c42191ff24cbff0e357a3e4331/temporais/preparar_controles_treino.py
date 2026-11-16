"""Prepare only fixed k=1 development features while temporal screening runs."""
import cv2
from scripts.temporais.planos import ROOT,read,build_round_plan,save
from scripts.temporais.treinamento import build_records


def run():
    cv2.setNumThreads(2)
    inventory=read(ROOT/'resultados/conferencia_temporal/batch__20261018T144903670203Z/inventario_validado.json')
    references=read(ROOT/'analise/referencias_temporais_20261018.json')
    samples=[s for s in inventory['samples'] if s['split']=='train'];completed=[]
    for family in ('limiarizacao','blobs','watershed'):
        reference=references[family+'_hibrido']['reference']
        condition=build_round_plan(0,family,'hibrido',reference,{})['conditions']
        directory=ROOT/f'algoritmos/hibridos/modelos/{family}/temporal/cycle_20261018/features'
        records=build_records(reference,condition,samples,directory)
        completed.append(dict(family=family,samples=len(records['k1']),fingerprint=records['k1'][0]['fingerprint'],fits=0))
        save(ROOT/'analise/preparacao_controles_treino_temporal.json',completed)
        print('CONTROL FEATURES READY',family,flush=True)

if __name__=='__main__':run()
