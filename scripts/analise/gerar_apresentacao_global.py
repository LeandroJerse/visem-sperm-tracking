"""Build a self-contained interactive research presentation from saved evidence."""
import base64
import json
from pathlib import Path
from scripts.analise.sintese_global_20261028 import ROOT, OUT

def main():
    template=Path(__file__).with_name('apresentacao_global.template.html').read_text(encoding='utf-8')
    data=json.loads((OUT/'evidencias.json').read_text(encoding='utf-8'))
    batch=ROOT/'resultados/modernos/yolo/final/batch__20261026T223107667644Z'
    images={p:'data:image/png;base64,'+base64.b64encode((batch/f'imagens/yolo/{p}_100.png').read_bytes()).decode() for p in ('14','24','82')}
    links=[]
    index=json.loads((ROOT/'resultados/modernos/yolo/indice.json').read_text(encoding='utf-8'))
    for panel in index['panels']:
        folder=Path(panel['batch'])/'csv_individuos'
        verification=json.loads((folder/'verificacao.json').read_text(encoding='utf-8'))
        assert verification['status']=='verified'
        for name in ('resumo','por_quadro','pares_tp','erros_fp_fn','deteccoes'):
            target=folder/f'{name}.csv';assert target.exists()
            links.append(dict(label=f"{panel['phase']} · {name}",href='../../'+target.relative_to(ROOT).as_posix()))
    html=template.replace('__HERO__',images['82']).replace('__DATA__',json.dumps(data,ensure_ascii=False)).replace('__IMAGES__',json.dumps(images)).replace('__CSV__',json.dumps(links,ensure_ascii=False))
    media=[]
    for panel in index['panels']:
        if panel['phase']=='selection_images':continue
        entries=[('YOLO',Path(panel['batch']),'yolo')]+[(c['track'],Path(c['path']),c['condition']) for c in panel['controls']]
        for key,source,condition in entries:
            relative='../../'+source.relative_to(ROOT).as_posix()
            people={}
            for video in sorted(source.glob(f'{condition}__video_*.mp4')):
                participant=video.stem.split('_')[-1]
                frames=[]
                for image in (source/'imagens'/condition).glob(f'{participant}_*.png'):
                    frames.append(dict(frame=int(image.stem.split('_')[-1]),path=relative+'/'+image.relative_to(source).as_posix()))
                frames.sort(key=lambda r:r['frame'])
                assert frames,(source,condition,participant)
                people[participant]=dict(video=relative+'/'+video.name,images=frames)
            assert len(people)==4,(key,people)
            media.append(dict(key=key,phase=panel['phase'],condition=condition,batch=relative,people=people,plan=json.loads((source/'plano.json').read_text(encoding='utf-8'))))
    gallery=Path(__file__).with_name('galeria_global.html').read_text(encoding='utf-8').replace('__MEDIA__',json.dumps(media,ensure_ascii=False))
    markup,script=gallery.split('<script>',1)
    html=html.replace('<section id="evidencias">',markup+'<section id="evidencias">').replace('</body>','<script>'+script+'</body>')
    html=html.replace('<a href="#evidencias">Evidências</a>','<a href="#algoritmos">Algoritmos e mídia</a>')
    variant=Path(__file__).with_name('mapa_variantes_global.html').read_text(encoding='utf-8')
    variant_markup,variant_script=variant.split('<script>',1)
    html=html.replace('<section id="evolucao">',variant_markup+'<section id="evolucao">').replace('</body>','<script>'+variant_script+'</body>')
    html=html.replace('<a href="#evolucao">Evolução</a>','<a href="#variantes">Mapa de variantes</a>')
    (OUT/'index.html').write_text(html,encoding='utf-8')
    import re
    (ROOT/'tmp/apresentacao_global_interacao.js').write_text('\n'.join(re.findall(r'<script>(.*?)</script>',html,re.S)),encoding='utf-8')
    (OUT/'midias.json').write_text(json.dumps(media,ensure_ascii=False,indent=2),encoding='utf-8')
    print(OUT/'index.html')

if __name__=='__main__':main()
