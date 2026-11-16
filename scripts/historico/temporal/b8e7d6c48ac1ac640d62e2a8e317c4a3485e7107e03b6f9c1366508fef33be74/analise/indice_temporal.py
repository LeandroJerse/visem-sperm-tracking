"""Human-readable artifact index; never selects models or reruns inference."""
from pathlib import Path
from html import escape
from scripts.temporais.planos import ROOT,read


def generate():
    index=read(ROOT/'resultados/ciclo_temporal_20261018.json');entries={**index['rounds'],**index.get('panels',{})};sections=[]
    def link(path,label):return f'<a href="{escape(Path(path).resolve().as_uri())}">{escape(label)}</a>'
    def score(trial):
        value=trial['summary']['aggregate']['por_grupo']['individuos']['f1']
        return 'N/D' if value is None else f'{value:.4f}'
    for family in ('limiarizacao','blobs','watershed'):
        for variant in ('classico','hibrido'):
            key=f'{family}_{variant}';rows=[]
            for stage in [f'round{i}' for i in range(6)]+['historical_panel','selection_images','selection','final']:
                if key+'/'+stage not in entries:
                    rows.append(f'<tr><td>{stage}</td><td colspan="5">Ainda não concluído</td></tr>');continue
                batch=Path(entries[key+'/'+stage]);plan=read(batch/'plano.json');summary=read(batch/'resumo.json');execution=read(batch/'execucao.json')
                trials=summary['trials'];control=next(t for t in trials if t['id']=='k1')
                if stage=='final':
                    chosen=next(t for t in trials if t['id']==plan['freeze']['winner']);label='Congelado: '+chosen['id']
                else:
                    chosen=max(trials,key=lambda t:t['summary']['aggregate']['por_grupo']['individuos']['f1'] if t['summary']['aggregate']['por_grupo']['individuos']['f1'] is not None else -1);label='Melhor observado: '+chosen['id']
                alternatives=[t for t in trials if t['id']!='k1']
                alternative=(alternatives[0] if stage=='final' else max(alternatives,key=lambda t:t['summary']['aggregate']['por_grupo']['individuos']['f1'] if t['summary']['aggregate']['por_grupo']['individuos']['f1'] is not None else -1)) if alternatives else None
                comparison=(score(alternative)+'<br><small>'+escape(alternative['id'])+'</small>') if alternative else '—<br><small>Somente controle</small>'
                links=[link(batch/'relatorio.pdf','PDF'),link(batch/'imagens/index.html','Imagens'),link(batch/'resumo.json','Métricas')]
                if (batch/'index.html').exists():links.insert(0,link(batch/'index.html','Vídeos MP4'))
                rows.append(f'<tr><td><b>{escape(stage)}</b><br><small>{escape(plan["evaluation_scope"])}</small></td><td>{len(plan["samples"])}</td><td>{score(control)}</td><td>{comparison}</td><td>{escape(label)}<br><small>{escape(execution["status"])}</small></td><td>{" · ".join(links)}</td></tr>')
            sections.append(f'<section><h2>{family} — {variant}</h2><table><thead><tr><th>Etapa / escopo</th><th>Quadros</th><th>F1 k=1</th><th>F1 alternativa</th><th>Resultado / estado</th><th>Arquivos</th></tr></thead><tbody>{"".join(rows)}</tbody></table></section>')
    page='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Ciclo temporal do TCC</title>
<style>body{font:16px system-ui;margin:30px;color:#163947;background:#f4f7f9}section{background:white;padding:20px;margin:22px 0;border-radius:8px}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #dbe3e7}small{font-size:12px;color:#506575}a{color:#006b8c}th{background:#eaf1f5}</style>
<h1>Comparações temporais — TCC</h1><p>F1 principal: localização dos indivíduos 0+2, IoU ≥ 0,50 e pareamento exclusivo. Dados historicamente expostos.</p>
<p>Compare k=1 e alternativa dentro da mesma linha, inclusive quando a alternativa for pior. Piloto, desenvolvimento aparente, OOF, validação aninhada e painéis têm escopos distintos. Nos vídeos finais, a decisão indicada é a congelada na seleção; não foi escolhida pelo resultado final.</p>
<p>Estados: <b>complete</b> inclui conferência registrada; <b>computed_artifacts_pending_visual_review</b> ainda exige inspeção visual. PDFs e vídeos podem ser abertos pelos links.</p>'''+''.join(sections)+'</html>'
    target=ROOT/'resultados/ciclo_temporal_20261018.html';target.write_text(page,encoding='utf-8');return target

if __name__=='__main__':print(generate())
