"""Write the closing analysis only after all panels pass the final audit."""
from pathlib import Path
from scripts.temporais.planos import ROOT,read,save
from scripts.pequenos.paineis.painel import INDEX
from scripts.temporais.frames import file_digest


def fmt(value):
    return 'N/A' if value is None else f'{value:.4f}'


def main():
    index=read(INDEX)
    audit_path=ROOT/'analise/auditoria_paineis_pequenos_20261020.json'
    audit=read(audit_path)
    if index['status']!='complete_audited' or audit['status']!='complete':
        raise ValueError('complete audit required')
    lines=['# Seleção e vídeos — ciclo de pequenos — 20/10/2026','',
           'Seis trilhas independentes: limiarização, Blobs e Watershed, cada uma clássica e híbrida.',
           'Critério principal: F1 de localização das classes 0 e 2 agrupadas, IoU ≥ 0,50 e pareamento exclusivo.',
           'Troca 0/2 corretamente localizada permanece TP de indivíduo; classificação é diagnóstico separado.','',
           f'Conferidos: {len(audit["checks"])} painéis, {audit["videos"]} MP4, {audit["images"]} imagens comparativas, '
           f'{len(audit["checks"])} PDFs/{audit["pages"]} páginas e {audit["encoded_frames"]} frames codificados nas comparações.',
           'Nenhum novo treinamento experimental: modelos completos do round4, ajustados nos nove participantes de desenvolvimento.',
           'As referências anteriores usam predições históricas conferidas e vídeos reexportados sobre os pixels originais.','',
           '[Abrir vídeos, galerias e PDFs](../resultados/paineis_pequenos_20261020.html)','',
           '## Vídeos de seleção e congelamento','',
           '| Trilha | F1 referência | F1 controle k1 | Candidata | F1 candidata | Pequenos referência → candidata | Decisão |',
           '|---|---:|---:|---|---:|---|---|']
    export=[]
    for key in index['plans']:
        for phase in ('selection','final'):
            batch=Path(index['panels'][key+'/'+phase]);data=read(batch/'resumo.json')
            trials={r['id']:r for r in data['trials']}
            candidate=next(cid for cid in trials if cid not in ('frozen','k1'))
            for cid,trial in trials.items():
                metric=trial['summary']['aggregate']['por_grupo']['individuos']
                small=trial['summary']['aggregate']['cobertura_por_classe']['2']
                export.append(dict(track=key,phase=phase,condition=cid,metric=metric,small=small,
                                   bootstrap=data['bootstrap'].get(cid),batch=str(batch),
                                   selected_before_final=index['freezes'][key]['winner']==cid))
            if phase=='selection':
                def f(cid):return trials[cid]['summary']['aggregate']['por_grupo']['individuos']['f1']
                def s(cid):
                    small=trials[cid]['summary']['aggregate']['cobertura_por_classe']['2']
                    return f'{small["localizadas"]}/{small["anotacoes"]}'
                decision=index['freezes'][key]
                lines.append(f'| {key} | {f("frozen"):.4f} | {f("k1"):.4f} | {candidate} | {f(candidate):.4f} | {s("frozen")} → {s(candidate)} | {decision["winner"]} |')
    promoted=[key for key,lock in index['freezes'].items() if lock['promoted']]
    lines.extend(['',('Promovidas: '+', '.join(promoted)+'.') if promoted else
                  'Nenhuma candidata superou estritamente os dois controles; as seis referências anteriores foram mantidas.',
                  'A decisão foi congelada nas seis trilhas antes de despachar qualquer vídeo final. Empate mantém a referência.',
                  'Os controles não foram escolhidos retroativamente como candidatas. Perdas e condições não promovidas permanecem disponíveis.','',
                  '## Painel final histórico — sem nova seleção','',
                  '| Trilha | Condição | Precisão | Recall | F1 0+2 | TP | FP | FN | Pequenos localizados/GT | Congelada |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---|---|'])
    for row in export:
        if row['phase']!='final':continue
        m=row['metric'];s=row['small']
        lines.append(f'| {row["track"]} | {row["condition"]} | {fmt(m["precisao"])} | {fmt(m["recall"])} | {fmt(m["f1"])} | {m["tp"]} | {m["fp"]} | {m["fn"]} | {s["localizadas"]}/{s["anotacoes"]} | {"sim" if row["selected_before_final"] else "não"} |')
    lines.extend(['','## Interpretação e limites','',
        'Os resultados são exploratórios: os dados já foram vistos historicamente e a shortlist foi adaptada no desenvolvimento. '
        'O painel final não deve ser descrito como teste inédito ou confirmação independente.',
        'Os denominadores contam ocorrências anotadas em quadros, não espermatozoides únicos. Não há rastreamento. '
        'Os gráficos de classe2 permitem verificar se um F1 agrupado melhor esconde perda dos pequenos.',
        'Os intervalos dos PDFs usam bootstrap pareado por participante, com 2.000 réplicas; quatro participantes oferecem pouca precisão '
        'e esse procedimento não corrige exposição prévia ou seleção adaptativa.',
        'No Blobs clássico, r4c01 é exatamente a referência temporal k9. A emenda operacional certifica código, parâmetros e inventário '
        'antes de compartilhar as predições. Seus resultados iguais não são duas replicações independentes. Tempos de replay são N/A.',
        'As propostas voltadas aos pequenos devem ser julgadas pelos falsos positivos, pelo F1 e pela cobertura de pequenos em conjunto. '
        'Maior recall isolado não demonstra melhora do detector.',
        'Nenhuma configuração foi ajustada a partir dos vídeos finais. Este fechamento não inicia treinamento de YOLO.','',
        '## Evidências','',
        '- [Auditoria final](auditoria_paineis_pequenos_20261020.json)',
        '- [Revisão visual](verificacao_visual_paineis_pequenos_20261020.json)',
        '- [Execução, falhas preservadas e emenda operacional](execucao_paineis_pequenos_20261020.md)',
        '- [Equivalência do replay idêntico](equivalencia_reuso_blobs_20261020.json)',
        '- [Tabela de métricas rastreável](tabela_paineis_pequenos_20261020.json)',''])
    save(ROOT/'analise/tabela_paineis_pequenos_20261020.json',
         dict(audit_sha256=file_digest(audit_path),rows=export))
    path=ROOT/'analise/analise_paineis_pequenos_20261020.md'
    path.write_text('\n'.join(lines),encoding='utf-8')
    print(path)


if __name__=='__main__':main()
