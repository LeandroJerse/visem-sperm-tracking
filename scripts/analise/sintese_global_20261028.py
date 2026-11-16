"""Consolidate saved experiments without rerunning inference or selection."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'analise/sintese_global_20261028'

def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def main():
    OUT.mkdir(exist_ok=True)
    sources = ['resultados/modernos/yolo/indice.json',
               'analise/conclusao_ciclo_temporal_20261018.json',
               'analise/tabela_paineis_pequenos_20261020.json']
    index, temporal, small = [read(p) for p in sources]
    labels = {'limiarizacao_classico':'Limiar clássico','limiarizacao_hibrido':'Limiar híbrido',
              'blobs_classico':'Blobs clássico','blobs_hibrido':'Blobs híbrido',
              'watershed_classico':'Watershed clássico','watershed_hibrido':'Watershed híbrido'}
    rows = []
    for panel in index['panels']:
        for key, summary in [('YOLO',panel['summary'])]+[(c['track'],c['summary']) for c in panel['controls']]:
            aggregate = summary['aggregate']
            m = aggregate['por_grupo']['individuos']
            assert abs(m['f1']-2*m['tp']/(2*m['tp']+m['fp']+m['fn']))<1e-12
            participants = {p:a['por_grupo']['individuos'] for p,a in summary['by_participant'].items()}
            assert all(sum(a[k] for a in participants.values())==m[k] for k in ('tp','fp','fn'))
            rows.append(dict(phase=panel['phase'],system=labels.get(key,key),key=key,
                metric=m,coverage=aggregate['cobertura_por_classe'],participants=participants,
                macro_f1=sum(a['f1'] for a in participants.values())/len(participants),
                clusters=aggregate['por_grupo']['aglomerados'],frames=aggregate['quantidade_quadros']))
        phase_rows = [r for r in rows if r['phase']==panel['phase']]
        assert len({r['metric']['tp']+r['metric']['fn'] for r in phase_rows})==1
        assert len({r['frames'] for r in phase_rows})==1
    evidence = dict(rows=rows,temporal=temporal['records'],small=small['rows'],
        sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
        checks='F1 recomputed from counts; participant counts reconciled; equal frame and GT totals in each phase',
        metric='F1 micro individuals 0+2, exclusive maximum-cardinality matching IoU>=0.50',
        historical_exposure=True)
    (OUT/'evidencias.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Análise global — detecção de indivíduos','',
      'Data: 28/10/2026. Consolidação de predições e resumos existentes; nenhuma nova inferência, seleção ou treinamento.',
      '','## Base comum e limites da comparação','',
      'O objetivo principal é localizar classes 0 e 2 como indivíduos. F1 = 2TP/(2TP+FP+FN), com contagens somadas. Pareamento exclusivo, IoU ≥ 0,50, máxima cardinalidade e depois soma de IoU. Trocas 0/2 não retiram TP de localização. Aglomerados são diagnóstico separado.',
      'Os sete sistemas abaixo compartilham quadros, anotações e avaliador nos painéis recentes. As auditorias anteriores verificaram IDs e caixas anotadas; esta síntese reconcilia contagens por participante, denominadores e fórmula do F1. Igualdade de avaliação não significa igualdade de orçamento de treinamento.',
      'Históricos de F1 classe 0, médias por classe, resultados OOF e mAP não entram no mesmo ranking. Um F1 agregado histórico não permite recuperar F1 0+2 sem caixas ou contagens adequadas. As reavaliações recentes fornecem a base comum das escolhas congeladas, não de todas as candidatas históricas.',
      '','## Resultados comparáveis por etapa','']
    for phase in ('selection_images','selection','final'):
        lines.extend([f'### {phase}','','|Sistema|TP|FP|FN|Precisão|Recall|F1 micro|F1 macro participante|Classe 2 localizada/GT|','|---|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for r in rows:
            if r['phase']!=phase:continue
            m=r['metric'];c=r['coverage']['2']
            lines.append(f"|{r['system']}|{m['tp']}|{m['fp']}|{m['fn']}|{m['precisao']:.6f}|{m['recall']:.6f}|{m['f1']:.6f}|{r['macro_f1']:.6f}|{c['localizadas']}/{c['anotacoes']}|")
    lines.extend(['','## Interpretação científica','',
      'YOLO lidera no micro, mas Blobs híbrido lidera no macro por participante (0,767267 contra 0,707772). YOLO supera Blobs híbrido em dois dos quatro participantes finais. Seleção é dado usado na escolha e não estimativa independente.',
      'YOLO lidera o F1 micro final (0,811953), contra 0,782017 do Blobs híbrido. A diferença é 0,029935, mas o IC95% exploratório pareado por participante [-0,199929; 0,080612] inclui zero. Apenas quatro participantes e exposição histórica impedem uma conclusão confirmatória.',
      'YOLO não lidera os vídeos de seleção: 0,639231 contra 0,6694 do Blobs clássico. Ranking varia entre populações. A confiança 0,20 foi fixada nas imagens e não reajustada no final.',
      'O final contém 159452 ocorrências individuais: 156516 classe 0 e 2936 classe 2 (1,84%). Todos os pequenos finais pertencem ao participante 82. Assim, F1 micro elevado pode coexistir com cobertura zero dos pequenos; não significa capacidade de detectar qualquer espermatozoide.',
      'YOLO localiza 0/2936 pequenos; Blobs híbrido 2/2936; Watershed clássico 445/2936. Cobertura por classe não é F1 de classe: não atribuímos falsos positivos do detector binário a um subtipo que ele não prevê.',
      '','## Evolução e escolha anterior ao final','',
      'O ciclo temporal avaliou k=1 contra agregações de k frames. Foram mantidos limiar clássico e ambos Watershed em k1. Limiar híbrido adotou mediana alinhada k7; Blobs clássico, mediana alinhada k9; Blobs híbrido, máximo k3. O maior F1 observado no final não pode substituir retrospectivamente essas escolhas.',
      'O ciclo de pequenos executou round0–5 nas seis trilhas. Round5 usa nove folds externos e escolha LOGO interna. Ele estima o procedimento de escolha, não uma configuração única. Rounds iniciais e OOF usado na escolha são resultados de desenvolvimento, não teste independente.',
      'Nos vídeos de seleção do ciclo de pequenos, somente Watershed híbrido promoveu a candidata r4c01 (0,3411→0,3431); seu F1 final ficou praticamente igual (0,6079→0,6078). A limiarização candidata melhora no final, mas perdeu na seleção e não foi promovida. Nenhuma melhoria ampla dos pequenos foi demonstrada.',
      '','## Treinamento e justiça','',
      'Clássicos usam parâmetros selecionados, sem treinamento supervisionado de pesos. Híbridos usam propostas clássicas e filtros SVM, com normalização aprendida no treino. O ciclo recente empregou 133 quadros de nove participantes; o round5 aninhado separou participantes externos e internos.',
      'YOLO11s usa pré-treino externo, 1312 imagens de treino e 444 de validação, e uma classe derivada indivíduo para 0/2. A comparação mede sistemas completos; não isola arquitetura nem benefício causal da aprendizagem profunda. Os dados originais são preservados.',
      'Participantes de desenvolvimento: 11,15,19,21,22,23,35,36,60. Validação YOLO: 12,30,47. Seleção: 13,29,52,54. Final: 14,24,38,82. São contagens por quadro, não indivíduos únicos; quadros adjacentes são dependentes.',
      '','## Históricos fora do ranking principal','',
      'Limiar clássico s099/s101: máximo final descritivo 0,566796; escolha por seleção s068: 0,019524. Blobs clássico s103: máximo final descritivo 0,656233; s052 escolhido pela seleção: 0,489895. Esses máximos respondem a outra pergunta e não são escolhas prospectivas.',
      'Primeiro limiar híbrido: s017 escolhido antes do final 0,448025; s004 máximo final descritivo 0,628425. Primeiro Blobs híbrido: s004 final 0,506888. Watershed híbrido no ciclo classe0: 0,613798 sob métrica classe0, portanto não comparável diretamente a F1 0+2. Novos painéis agrupados substituem essa comparação apenas para seus controles explicitamente reavaliados.',
      '','## Conclusão e próximos contrastes','',
      'Há evidência descritiva favorável ao YOLO e ao Blobs híbrido no agregado final, sem solução satisfatória para pequenos. A diferença entre micro e macro e a variação por participante devem acompanhar o ranking.',
      'Um próximo estudo deve fixar protocolo e orçamento antes dos experimentos, usar avaliação agrupada por participante, comparar resolução/recortes com controle de falsos positivos e reservar dados realmente novos. Não reajustar pelo painel final já observado. Essas propostas não foram executadas nesta análise.',
      '','## Fontes',''])
    for p in sources:lines.append(f'- {p}; SHA256 {evidence["sources"][p]}')
    for p in ['conclusao_limiarizacao.md','conclusao_blobs.md','conclusao_fluxo_limiarizacao_hibrida.md','conclusao_fluxo_blobs_hibrido.md','conclusao_watershed_hibrido_classe0.md','analise_pequenos_round1_5_20261019.md','analise_paineis_pequenos_20261020.md','conclusao_yolo_20261026.md']:
        lines.append(f'- [Registro {p}](../{p})')
    (OUT/'analise_global.md').write_text('\n'.join(lines),encoding='utf-8')
    print(OUT)

if __name__=='__main__':main()
