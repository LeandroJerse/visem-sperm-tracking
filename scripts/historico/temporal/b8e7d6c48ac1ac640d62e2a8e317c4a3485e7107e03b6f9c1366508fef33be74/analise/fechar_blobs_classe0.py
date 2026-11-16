"""Publish verified cycle links and a descriptive comparison for presentation."""
import hashlib,json,os
from html import escape
from pathlib import Path
from urllib.parse import quote
from scripts.analise.metricas_classe0 import summarize,metric
from scripts.analise.relatorio_classe0 import report

ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    index=ROOT/'resultados/frame-to-frame/blobs_hibrido/ciclo_classe0.json';cycle=read(index)
    selection=ROOT/cycle['selection'];stages={s:ROOT/read(selection/f'videos_{s}_concluidos.json')['directory'] for s in ('selecao','final')}
    for stage,directory in stages.items():
        assert read(directory/'execucao.json')['status']=='completed'
        data=read(directory/'resumo.json');checks=[]
        for result in data['results']:
            rows=[]
            for path in sorted(directory.glob(f'predicoes_{result["id"]}_video-*.jsonl')):
                rows.extend(json.loads(line) for line in path.open(encoding='utf-8'))
            assert summarize(rows)==result['summary']
            assert len({(r['video_id'],r['frame']) for r in rows})==len(rows)
            checks.append({'id':result['id'],'frames':len(rows),'saved_rows_match_summary':True})
        save(directory/'verificacao_predicoes_salvas.json',checks)
    final=read(stages['final']/'resumo.json');champion=read(selection/'congelamento_final.json')['champion']
    chosen=next(r for r in final['results'] if r['id']==champion)
    classical=read(ROOT/'resultados/frame-to-frame/blobs_hibrido/reavaliacao_classicos_videos_classe0.json')
    comparison=ROOT/'resultados/frame-to-frame/blobs_hibrido/comparacao_classe0';comparison.mkdir(exist_ok=True)
    results=[{'id':'clássico '+r['id'],'summary':r['summary']} for r in classical['results']]+[{'id':'híbrido '+r['id'],'summary':r['summary']} for r in final['results']]
    expected={v:s['principal']['por_classe']['0']['tp']+s['principal']['por_classe']['0']['fn'] for v,s in chosen['summary']['by_video'].items()}
    for result in results:
        assert {v:s['principal']['por_classe']['0']['tp']+s['principal']['por_classe']['0']['fn'] for v,s in result['summary']['by_video'].items()}==expected
    summary={'title':'Blobs | comparação final da classe 0','sections':[{'title':'5.910 quadros dos participantes 14, 24, 38 e 82','description':'Clássicos reavaliados a partir das caixas salvas; híbridos executados nos mesmos vídeos e anotações. Todos os cinco clássicos históricos são mostrados, sem selecionar outro modelo após o final.','results':results}],
      'decision_text':f'Campeão híbrido congelado na seleção: {champion}. Maior F1 não significa maior recall.',
      'notes':['Novo híbrido: F1 0,7667, precisão 0,7694, recall 0,7639. Controle híbrido: F1 0,7348, precisão 0,6605, recall 0,8281.',
      'O novo híbrido reduziu 30.793 falsos positivos, mas encontrou 10.037 ocorrências anotadas a menos que o controle. São ocorrências por quadro, não indivíduos únicos.',
      'Melhor clássico neste painel descritivo: s084, F1 0,5989. Esses dados foram historicamente observados; não alegar generalização em teste inédito.',
      'O conjunto de seleção teve F1 0,5266; o final, 0,7667. São participantes diferentes, não uma melhora temporal do treinamento.',
      'O binário só emite classe 0. Classes 1 e 2 continuam presentes e seus erros aparecem nas tabelas.'],
      'participant_result':chosen['summary']}
    save(comparison/'resumo.json',summary)
    if not (comparison/'relatorio.pdf').exists():report(comparison)
    output=ROOT/'analise/apresentacao_tcc_classe0.html';links=[]
    def url(path):
        assert path.exists(),path
        links.append(str(path.relative_to(ROOT)))
        return quote(os.path.relpath(path,output.parent).replace('\\','/'),safe='/')
    def link(path,label):return f'<a href="{url(path)}">{escape(label)}</a>'
    parts=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>TCC — Blobs classe 0</title><style>body{font:17px system-ui;max-width:1100px;margin:40px auto;padding:0 24px;background:#f1f5f7;color:#183348}section{background:white;padding:24px;margin:20px 0;border-radius:12px}a{color:#08748b}video,img{width:100%;max-width:1000px}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}table{border-collapse:collapse}small{color:#465a69}</style><h1>TCC — Blobs híbrido: classe 0</h1><p>Ciclo concluído em 06/10/2026: 283 ajustes, round0–round5, seleção e 20 vídeos comparativos.</p>']
    parts.append('<section><h2>Resultado completo</h2><table><tr><th>Modelo</th><th>Precisão</th><th>Recall</th><th>F1</th></tr>')
    for r in results:
        m=metric(r['summary']);parts.append('<tr><td>'+escape(r['id'])+'</td>'+''.join(f'<td>{m[k]:.4f}</td>' for k in ('precisao','recall','f1'))+'</tr>')
    parts.append('</table><p>Menos falsos positivos, mas perda de recall em relação ao controle. Base original preservada. Dados historicamente observados; detecção quadro a quadro não é tracking.</p>'+link(comparison/'relatorio.pdf','PDF da comparação')+' · '+link(ROOT/'analise/metodologia_blobs_classe0_20261006.md','Metodologia de treinamento')+'</section>')
    for v,label in [('38','Exemplo com maior F1 final: 0,8726'),('24','Cena densa: F1 0,7499'),('14','Caso difícil: F1 0,5844')]:
        media=stages['final']/'midia';mp4=media/f'{champion}__video-{v}.mp4';poster=media/f'{champion}__video-{v}__frame-700.jpg'
        parts.append(f'<section><h2>Blobs híbrido — vídeo {v}</h2><p>{label}. Modelo {champion}, congelado antes da avaliação final.</p><video controls preload="none" poster="{url(poster)}" src="{url(mp4)}"></video><p>'+link(mp4,'Abrir MP4')+' · '+link(poster,'Amostra no quadro 700')+'</p></section>')
    limiar=ROOT/'resultados/videos/limiarizacao_hibrido/final/batch__20261005T210821249542Z/midia';lp=limiar/'s017__video-24.mp4'
    parts.append('<section><h2>Limiarização híbrida — vídeo 24</h2><p>s017 teve o maior F1 nos vídeos de seleção históricos. O vídeo usa a métrica antiga de indivíduos 0/2 agrupados; não comparar diretamente com o F1 classe 0 acima. Mostra limitações em uma cena densa.</p><video controls preload="none" poster="'+url(limiar/'s017__video-24__preview.jpg')+'" src="'+url(lp)+'"></video><p>'+link(lp,'Abrir MP4 da limiarização')+'</p><p>Watershed híbrido: não foi localizado vídeo pronto; não confundir com vídeos do watershed clássico.</p></section>')
    parts.append('<section><h2>Todos os artefatos</h2><ul>')
    for stage,p in stages.items():parts.append('<li>'+link(p/'assistir.html','Todos os vídeos de '+stage)+' · '+link(p/'relatorio.pdf','PDF')+'</li>')
    parts.append('<li>'+link(selection/'imagens/index.html','60 imagens de seleção para os três modelos')+'</li>')
    for n,rel in cycle['rounds'].items():
        p=ROOT/rel;parts.append('<li>round'+n+': '+link(p/'relatorio.pdf','PDF')+' · '+link(p/'imagens/index.html','Imagens')+'</li>')
    parts.append('</ul></section></html>');output.write_text(''.join(parts),encoding='utf-8')
    save(ROOT/'analise/verificacao_apresentacao_classe0.json',{'all_local_links_exist':True,'targets':links,'browser_rendering_verified':False,'note':'Links e mídia local conferidos; interface HTML não inspecionada no navegador.'})
    cycle.update(status='completed',videos={k:str(v.relative_to(ROOT)) for k,v in stages.items()},champion=champion,presentation=str(output.relative_to(ROOT)));save(index,cycle)
    print(output)
if __name__=='__main__':main()
