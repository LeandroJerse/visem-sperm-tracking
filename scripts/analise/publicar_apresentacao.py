"""Package the presentation and its referenced public evidence in an isolated repository."""
import hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'analise/sintese_global_20261028'
DEST=ROOT/'scripts/apresentacao-publica'
DEST.mkdir(exist_ok=True)
html=(SOURCE/'index.html').read_text(encoding='utf-8')
mapping={}
def asset(url):
    path=(SOURCE/url).resolve()
    if not path.is_file():return '#algoritmos'
    key=hashlib.sha256(str(path.relative_to(ROOT)).encode()).hexdigest()[:12]
    target=Path('assets')/key/path.name
    (DEST/target).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(path,DEST/target)
    mapping[url]=target.as_posix()
    return target.as_posix()
media=json.loads((SOURCE/'midias.json').read_text(encoding='utf-8'))
for m in media:
    for p in m['people'].values():
        asset(p['video'])
        for image in p['images']:asset(image['path'])
    for name in ('plano.json','relatorio.pdf'):asset(m['batch']+'/'+name)
for url in re.findall(r'href="([^"]+)"',html):
    if not url.startswith(('http','#')):asset(url)
for url in re.findall(r'"href":\s*"([^"]+)"',html):asset(url)
for old,new in sorted(mapping.items(),key=lambda x:-len(x[0])):html=html.replace(old,new)
# Resolve gallery links constructed at runtime, preserving the full plan in memory.
for m in media:
    old=m['batch'];a=mapping.get(old+'/plano.json','#algoritmos');b=mapping.get(old+'/relatorio.pdf','#algoritmos')
    html=html.replace('"batch": '+json.dumps(old), '"planUrl": '+json.dumps(a)+', "reportUrl": '+json.dumps(b)+', "batch": '+json.dumps(old))
html=html.replace('${selectedMedia.batch}/plano.json','${selectedMedia.planUrl}').replace('${selectedMedia.batch}/relatorio.pdf','${selectedMedia.reportUrl}')
video_lookup={p: mapping[f'../../resultados/modernos/yolo/final/batch__20261026T223107667644Z/yolo__video_{p}.mp4'] for p in ('14','24','82')}
html=html.replace('`../../resultados/modernos/yolo/final/batch__20261026T223107667644Z/yolo__video_${p}.mp4`','('+json.dumps(video_lookup)+')[p]')
html=html.replace('../../resultados/modernos/yolo/index.html','#algoritmos').replace('../../resultados/paineis_pequenos_20261020.html','#algoritmos')
html=html.replace('</head>','''<style>:root{--bg:#f4f7fb;--ink:#102b48;--muted:#536b81;--accent:#166775;--orange:#a44319;--line:#17395826}nav{background:#f4f7fbef}button,select{background:white;color:#102b48}.hero{background:#e8f0f7}.hero:before{opacity:.10;z-index:0;pointer-events:none}.hero>*{position:relative}.lead{color:#536b81}.track{background:#dce6ed}.barrow:hover{background:#dfe9ef}.detail{color:#536b81}.step p{color:#536b81}.timeline strong{color:#102b48}.tooltip{box-shadow:0 8px 35px #102b4833}.hero h1{font-size:clamp(52px,6vw,90px)}nav{gap:16px}.image{border-radius:8px}video{border-radius:8px}#zoom-dialog{background:#102b48!important}section{border-color:#17395826}</style></head>''')
html=html.replace('Encontrar indivíduos.<br><span class="accent">Medir sem atalhos.</span>','Detecção de indivíduos<br><span class="accent">Resultados e métodos</span>')
(DEST/'index.html').write_text(html,encoding='utf-8')
(DEST/'.nojekyll').touch()
(DEST/'README.md').write_text('# Apresentação do TCC\n\nAnálise científica de detecção de indivíduos 0 e 2. Aplicação estática HTML/CSS/JavaScript, sem instalação ou servidor de aplicação. Abra index.html ou publique via GitHub Pages.\n\nInclui sete sistemas, 56 vídeos e 896 imagens de avaliações existentes, filtros, zoom, métricas e fontes. Conteúdo derivado de VISEM-Tracking; preserva limitações da pesquisa. Não contém pesos treinados ou bases completas.\n\nAs mídias foram selecionadas por condição congelada; não representam indivíduos únicos. Dados historicamente expostos.\n',encoding='utf-8')
(DEST/'.gitignore').write_text('node_modules/\n.DS_Store\n',encoding='utf-8')
print(DEST)
