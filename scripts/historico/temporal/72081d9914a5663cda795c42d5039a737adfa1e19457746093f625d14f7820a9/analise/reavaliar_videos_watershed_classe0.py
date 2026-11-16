"""Recompute classical video boxes with the original strict class evaluator."""
import csv,json,hashlib
from pathlib import Path
from collections import defaultdict
from scripts.analise.metricas_classe0 import evaluated_row,summarize
from scripts.limiarizacao import executar_videos as classic
from scripts.hibridos.fluxo_blobs import annotation_array
ROOT=Path(__file__).resolve().parents[2]
def run():
    cycle=json.loads((ROOT/'resultados/frame-to-frame/watershed_hibrido/ciclo_classe0.json').read_text(encoding='utf-8'))
    freeze=ROOT/cycle['selection']/'congelamento_final.json'
    if not freeze.exists():raise ValueError('freeze champion before accessing final outcomes')
    old=ROOT/'resultados/videos/watershed/final/batch__20261003T173630992371Z'
    plan=json.loads((old/'plano.json').read_text(encoding='utf-8'))
    newplan=json.loads((ROOT/'scripts/watershed/videos/plano_final.json').read_text(encoding='utf-8'))
    assert plan['videos']==newplan['videos']
    annotations={}
    for v in plan['videos']:
        for a in v['anotacoes']:
            data=(ROOT/a['arquivo']).read_bytes()
            assert hashlib.sha256(data).hexdigest()==a['sha256']
            annotations[(v['video_id'],a['quadro'])]=annotation_array(classic.caixas_anotadas(classic.ler_anotacoes(data),640,480))
    results=[]
    for folder in sorted(old.glob('s*__*')):
        path=folder/'deteccoes.csv'
        if not path.exists():continue
        found=defaultdict(list)
        with path.open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                found[(row['video_id'],int(row['quadro']))].append([int(row['classe']),*[float(row[k]) for k in ('caixa_x_px','caixa_y_px','caixa_largura_px','caixa_altura_px')]])
        assert set(found)<=set(annotations)
        rows=[]
        for (video,frame),anns in annotations.items():
            boxes=found[(video,frame)]
            rows.append(evaluated_row({'video_id':video,'frame':frame,'annotations':anns},[b[1:] for b in boxes],[b[0] for b in boxes]))
        summary=summarize(rows)
        results.append({'id':folder.name.split('__')[0],'source':str(path.relative_to(ROOT)),'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'summary':summary})
        print(results[-1]['id'],summary['aggregate']['principal']['por_classe']['0'],flush=True)
    out=ROOT/'resultados/frame-to-frame/watershed_hibrido/reavaliacao_classicos_videos_classe0.json'
    if out.exists():raise FileExistsError(out)
    out.write_text(json.dumps({'protocol':'strict original class0, IoU0.5','same_video_plan':True,'source_plan_sha256':hashlib.sha256((old/'plano.json').read_bytes()).hexdigest(),'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':run()
