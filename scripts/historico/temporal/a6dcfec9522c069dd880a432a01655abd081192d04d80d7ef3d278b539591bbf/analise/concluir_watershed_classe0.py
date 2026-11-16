"""Reconcile completed outputs and build the Watershed class-0 delivery index."""
import json
import os
from html import escape
from pathlib import Path
from urllib.parse import quote
import numpy as np
from scripts.hibridos.ciclo_watershed_classe0 import ROOT, INDEX, read, save, digest
from scripts.analise.metricas_classe0 import summarize, reconstruct, metric
from scripts.analise.relatorio_watershed_classe0 import report


def audit_video(directory):
    summary=read(directory/'resumo.json');plan=read(directory/'plano.json');checks=[]
    assert read(directory/'execucao.json')['status']=='completed'
    media=read(directory/'midia.json')
    assert len(media)==plan['expected_videos']
    for item in media:
        assert item['decodificacao_conferida']
        assert digest(ROOT/item['arquivo'])==item['sha256']
    for source,expected in read(directory/'origens.json').items():
        assert digest(ROOT/source)==expected
    for item in plan['models']:
        assert digest(ROOT/item['model']/'model.joblib')==item['sha256']
    for result in summary['results']:
        rows=[]
        for video in plan['videos']:
            path=directory/f'predicoes_{result["id"]}_video-{video["video_id"]}.jsonl'
            current=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
            assert [r['frame'] for r in current]==list(range(video['quantidade_quadros']))
            assert {r['video_id'] for r in current}=={video['video_id']}
            assert reconstruct(current)==current
            rows.extend(current)
            checks.append({'file':path.name,'frames':len(current),'sha256':digest(path)})
            print('AUDIT',directory.parent.name,path.name,len(current),flush=True)
        assert summarize(rows)==result['summary']
    save(directory/'auditoria_final.json',{'all_geometry_metrics_recomputed':True,'all_summaries_equal':True,'files':checks})
    return summary


def uncertainty(round_summary, output):
    rows=round_summary['sections'][0]['results'];control=rows[0]
    best=max(rows,key=lambda r:metric(r['summary'])['f1']);nested=round_summary['sections'][1]['results'][0]
    def counts(item):
        return np.array([[v['principal']['por_classe']['0'][k] for k in ('tp','fp','fn')] for _,v in sorted(item['summary']['by_video'].items())])
    def f1(values):return 2*values[...,0]/(2*values[...,0]+values[...,1]+values[...,2])
    base=counts(control);draws=np.random.default_rng(42).integers(0,len(base),size=(20000,len(base)));results=[]
    for label,item in [('best_internal',best),('nested_rule',nested)]:
        candidate=counts(item);delta=f1(candidate[draws].sum(axis=1))-f1(base[draws].sum(axis=1))
        results.append({'contrast':label,'id':item['id'],'delta_f1':float(f1(candidate.sum(axis=0))-f1(base.sum(axis=0))),
                        'paired_participant_bootstrap_percentile95':np.quantile(delta,[.025,.975]).tolist(),
                        'participant_deltas':{v:float(f1(a)-f1(b)) for v,a,b in zip(sorted(control['summary']['by_video']),candidate,base)}})
    data={'seed':42,'replicates':20000,'unit':'participant, paired counts resampling',
          'limitations':'Exploratory shortlist and historical exposure. Descriptive uncertainty, not proof of generalization; frames are not independent observations.','results':results}
    if output.exists():assert read(output)==data
    else:save(output,data)
    return data


def run():
    cycle=read(INDEX);base=INDEX.parent;selection=ROOT/cycle['selection']
    freeze=read(selection/'congelamento_final.json');champion=freeze['champion']
    paths={stage:ROOT/read(selection/f'videos_{stage}_concluidos.json')['directory'] for stage in ('selecao','final')}
    results={stage:audit_video(path) for stage,path in paths.items()}
    assert digest(paths['selecao']/'resumo.json')==freeze['selection_summary_sha256']
    final=results['final'];chosen=next(r for r in final['results'] if r['id']==champion)
    classics=sorted(read(base/'reavaliacao_classicos_videos_classe0.json')['results'],key=lambda r:-metric(r['summary'])['f1'])
    assert classics
    for result in classics:
        assert result['summary']['aggregate']['quantidade_quadros']==5910
        assert set(result['summary']['by_video'])==set(chosen['summary']['by_video'])
        assert digest(ROOT/result['source'])==result['source_sha256']
    internal=[]
    for number,relative in cycle['rounds'].items():
        data=read(ROOT/relative/'resumo.json');best=max(data['sections'][0]['results'],key=lambda r:metric(r['summary'])['f1'])
        internal.append({'id':'round'+number,'summary':best['summary']})
    round5=read(ROOT/cycle['rounds']['5']/'resumo.json')
    stats=uncertainty(round5,base/'incerteza_round5_classe0.json')
    best_classic=max(classics,key=lambda r:metric(r['summary'])['f1'])
    out=base/'conclusao_classe0';out.mkdir(exist_ok=True)
    if (out/'resumo.json').exists():raise FileExistsError('delivery already generated')
    conditions=[dict(item['condition'],id=item['id']) for item in read(paths['final']/'plano.json')['models']]
    notes=[f"Campeão congelado: {champion}. Melhor clássico final descritivo: {best_classic['id']}. Não houve escolha de parâmetros pelos resultados finais.",
           '291 ajustes de modelos. Desenvolvimento: 133 imagens/9 participantes; seleção: 60 imagens e 5850 quadros/4 participantes; final: 5910 quadros/4 participantes.',
           'A cobertura de propostas no treino foi 48,71% (base), 48,92% (seed50), 49,58% (area60) e 49,72% (ambos). É cobertura geométrica antes do SVM, não recall final.',
           'O maior F1 interno reduziu FP de 2015 para 1119, mas TP caiu de 1384 para 1265. O ciclo não demonstrou aumento da quantidade de indivíduos encontrados no treino.',
           f"F1 aninhado 0,474991. Bootstrap exploratório pareado por participante: delta contra controle {stats['results'][1]['delta_f1']:.4f}, intervalo percentil95% [0,0064; 0,0705]. Não é prova de generalização: shortlist exploratória e exposição histórica.",
           'Bases e anotações não foram modificadas. Classe0 estrita; classes1/2 separadas. Dados historicamente observados; não são teste inédito. Não comparar números de painéis diferentes como ganho causal.',
           f'Gráfico por participante: campeão congelado {champion} nos vídeos finais. As contagens incluem quadros consecutivos; não são indivíduos únicos rastreados.']
    summary={'title':'Watershed híbrido | conclusão do ciclo classe 0',
             'sections':[{'title':'Vídeos finais — clássicos e híbridos','description':'Mesmos 5910 quadros e anotações, IoU0,50 e classe correta. Clássicos reavaliados das caixas salvas; final não seleciona configuração.','results':classics+final['results']},
                         {'title':'Vídeos de seleção — escolha do campeão','description':'5850 quadros; estes resultados definiram a escolha antes do final.','results':results['selecao']['results']},
                         {'title':'Evolução interna — máximos exploratórios por round','description':'133 quadros, LOGO. Máximos de busca; não representam cinco testes externos independentes.','results':internal}],
             'decision_text':f'Campeão congelado na seleção: {champion}. Concluir este ciclo não significa comprovar superioridade em qualquer cenário.',
             'notes':notes,'participant_result':chosen['summary'],'conditions':conditions}
    save(out/'resumo.json',summary);report(out)
    entries=[('Round0 reavaliado',ROOT/read(base/'reavaliacao_classe0.json')['batch']),*[(f'Round{k}',ROOT/v) for k,v in cycle['rounds'].items()],('Seleção em imagens',selection)]
    page=base/'classe0.html'
    def link(path,label):
        assert path.exists(),path
        return f'<a href="{quote(Path(os.path.relpath(path,page.parent)).as_posix())}">{escape(label)}</a>'
    body=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Watershed — classe 0</title>',
          '<style>body{font:18px system-ui;max-width:1100px;margin:32px auto;padding:0 18px;color:#163449;background:#f3f5f6}a{color:#086f88}section{background:white;padding:18px;margin:16px 0;border-radius:8px}li{margin:10px 0}video{width:100%;max-width:1000px}table{border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #ccd6dc}</style>',
          '<h1>Watershed híbrido — classe 0</h1>',f'<p>Campeão congelado: <strong>{champion}</strong>. Classe correta, IoU ≥ 0,50. Originais preservados.</p>',
          '<p>'+link(out/'relatorio.pdf','Abrir conclusão com gráficos e comparação aos clássicos')+'</p>',
          '<section><h2>Rounds e seleção em imagens</h2><ul>']
    for label,folder in entries:body.append('<li>'+escape(label)+': '+link(folder/'relatorio.pdf','PDF')+' · '+link(folder/'imagens/index.html','Galeria de imagens')+'</li>')
    body.append('</ul></section>')
    for stage,path in paths.items():
        body.append('<section><h2>Vídeos de '+('seleção' if stage=='selecao' else 'avaliação final')+'</h2><p>'+link(path/'relatorio.pdf','PDF')+' · '+link(path/'assistir.html','Todos os vídeos')+'</p>')
        for video in sorted((path/'midia').glob('*.mp4')):
            body.append('<p>'+link(video,video.stem)+'</p>')
        body.append('</section>')
    body.append('<p>Dados historicamente observados. F1 interno não substitui o resultado final. Os relatórios mostram perdas de recall e classes 1/2; os candidatos binários emitem somente classe 0.</p></html>')
    page.write_text('\n'.join(body),encoding='utf-8',newline='\n')
    save(out/'verificacao.json',{'video_boxes_recomputed':True,'summaries_reconciled':True,'frozen_champion':champion,'pdf_visual_review':'pending','gallery':str(page.relative_to(ROOT)),'script_sha256':digest(Path(__file__)),'renderer_sha256':digest(ROOT/'scripts/analise/relatorio_watershed_classe0.py')})
    print('DELIVERY',out,champion,metric(chosen['summary']),flush=True)


if __name__=='__main__':run()
