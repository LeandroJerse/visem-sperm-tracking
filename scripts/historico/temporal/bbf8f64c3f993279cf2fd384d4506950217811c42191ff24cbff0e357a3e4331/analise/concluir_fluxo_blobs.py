"""Build a watchable index and matched classical comparison from frozen outputs."""
import csv
import hashlib
import html
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def build():
    selection = ROOT/'resultados/frame-to-frame/blobs_hibrido/selecao/batch__20261005T225439100380Z'
    home = ROOT/'resultados/videos/blobs_hibrido'
    frozen = read(selection/'congelamento_final.json')
    assert frozen['primary'] == ['s004']
    primary = frozen['primary'][0]
    directories = {stage: ROOT/read(selection/f'videos_{stage}_concluidos.json')['directory'] for stage in ('selecao', 'final')}
    classic_directories = {'selecao': ROOT/'resultados/videos/blobs/selecao/batch__20260921T022547636341Z',
                           'final': ROOT/'resultados/videos/blobs/final/batch__20260921T034832637647Z'}
    comparison = {}
    cards = []
    def link(path):
        return Path(os.path.relpath(path, home)).as_posix()
    reports = [('Seleção em imagens', selection/'relatorio.pdf')]
    for n in range(2,6):
        paths = sorted((ROOT/f'resultados/frame-to-frame/blobs_hibrido/round{n}').glob('batch__*/relatorio.pdf'))
        reports.append((f'Round {n}',paths[-1]))
    for stage, directory in directories.items():
        assert read(directory/'execucao.json')['status'] == 'completed'
        data = read(directory/'resumo.json')
        current = next(row for row in data['results'] if row['id'] == primary)
        baseline_dir = classic_directories[stage]
        with (baseline_dir/'resumo_configuracoes.csv').open(encoding='utf-8-sig') as stream:
            baseline = list(csv.DictReader(stream))
        # Same frame counts, participants and immutable input hashes.
        old_plan = read(ROOT/f'scripts/blobs/videos/plano_{stage}.json')
        assert read(directory/'plano.json')['videos'] == old_plan['videos']
        assert all(int(row['quantidade_quadros']) == current['aggregate']['quantidade_quadros'] for row in baseline)
        assert all(int(row['anotacoes_classe_2']) == current['aggregate']['cobertura_por_classe']['2']['anotacoes'] for row in baseline)
        values = [{'id': row['configuracao_id'], 'kind': 'classic',
                   **{key: int(row[key+'_individuos']) for key in ('tp','fp','fn')},
                   'f1': float(row['f1_individuos'])} for row in baseline]
        values += [{'id': row['id'], 'kind': 'hybrid', **row['aggregate']['por_grupo']['individuos']} for row in data['results']]
        comparison[stage] = {'rows': values, 'hybrid_primary': primary, 'classic_selection_primary': 's052',
                             'sources': {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                         for path in (directory/'resumo.json',baseline_dir/'resumo_configuracoes.csv')}}
        reports.append(('Vídeos de '+stage,directory/'relatorio.pdf'))
        bars = ''.join(f'<div class="barrow"><span>{row["kind"]} {row["id"]}</span><div class="track"><b style="width:{row["f1"]*100:.3f}%"></b></div><strong>{row["f1"]:.4f}</strong></div>' for row in sorted(values,key=lambda r:-r['f1']))
        cards.append(f'<h2>Comparação: {stage}</h2><p>F1 de indivíduos, escala de 0 a 1; mesmas entradas. O ranking final é descritivo.</p>{bars}')
        metrics = current['aggregate']['por_grupo']['individuos']
        cards.append(f'<p>Escolha prévia {primary}: TP {metrics["tp"]:,}; FP {metrics["fp"]:,}; FN {metrics["fn"]:,}.</p>')
        cards.append(f'<p><a href="{link(directory/"assistir.html")}">Abrir galeria completa de {stage}</a></p>')
        for item in read(directory/'midia.json'):
            path = ROOT/item['arquivo']
            assert path.is_file()
            cards.append(f'<details {"open" if item["id"]==primary else ""}><summary>{stage} · {html.escape(item["id"])} · vídeo {item["video_id"]}</summary><video controls preload="none" src="{link(path)}"></video><p><a href="{link(path)}">Abrir MP4</a></p></details>')
    report_links = ''.join(f'<li><a href="{link(path)}">{label} — PDF</a></li>' for label,path in reports)
    document = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Blobs híbrido — vídeos e resultados</title>
<style>body{max-width:1100px;margin:30px auto;padding:0 20px;background:#14222d;color:#f1f4f6;font:16px system-ui}a{color:#86dbff}video{width:100%;margin-top:15px}details{margin:18px 0;padding:15px;background:#203340}summary{cursor:pointer}.notice{padding:20px;border-left:5px solid #f8b85b;background:#302d28}.barrow{display:flex;gap:12px;align-items:center;margin:8px 0}.barrow span{width:125px}.track{flex:1;background:#33444e;height:20px}.track b{display:block;background:#3db2bd;height:100%}h2{margin-top:40px}</style>
<h1>Blobs híbrido: fluxo concluído</h1><p>40 MP4s: 20 de seleção e 20 finais. Anotações à esquerda, detecções à direita. Clique para reproduzir, pausar ou ampliar.</p>
<div class="notice"><strong>O resultado final ainda é insuficiente.</strong> s004 foi escolhido antes dos finais: F1 0,5069, recall 0,4809 e pequenos 3/2.936. Supera s052 (0,4899), escolhido nos vídeos de seleção, mas fica abaixo do melhor clássico observado no final, s103 (0,6562). Nenhum ajuste foi feito usando o conjunto final.</div>
<h2>Relatórios e rastreabilidade</h2><ul>'''+report_links+'</ul>'+''.join(cards)+'</html>'
    (home/'assistir.html').write_text(document,encoding='utf-8')
    target = ROOT/'analise/comparacao_fluxo_blobs_hibrido.json'
    target.write_text(json.dumps(comparison,ensure_ascii=False,indent=2),encoding='utf-8')
    print(home/'assistir.html')


if __name__ == '__main__':
    build()
