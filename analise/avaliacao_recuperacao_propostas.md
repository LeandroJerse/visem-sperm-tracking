# Avaliação da recuperação de propostas

04/10/2026. Três algoritmos independentes; sem treinamento ou nova rodada.

Comparação previamente definida: configuração congelada, recuperação nas duas polaridades, recuperação com contraste local/correção de fundo e geometria. As condições são compostas; não isolam efeitos de parâmetros individuais.

Foram usados 133 quadros de treino (2.965 ocorrências de indivíduos, 93 pequenos) e 45 do painel exploratório (633 indivíduos, 41 pequenos). O painel já foi observado: não é teste inédito.

| Método | Cobertura indivíduos: atual → local | Pequenos: atual → local | Propostas/quadro: atual → local |
|---|---:|---:|---:|
| limiarizacao | 479/633 → 538/633 | 6/41 → 16/41 | 25.4 → 2590.6 |
| blobs | 415/633 → 507/633 | 0/41 → 2/41 | 17.2 → 3175.7 |
| watershed | 389/633 → 471/633 | 0/41 → 11/41 | 16.6 → 3992.6 |

## Interpretação e limite

A ampliação recupera propostas, mas produz milhares de candidatos por quadro. O ganho em pequenos é especialmente limitado em blobs. Não foi escolhida uma configuração vencedora nem alterado o comportamento padrão dos modelos existentes.

Cobertura significa alguma proposta com IoU >= 0,50; não exige pareamento exclusivo, não classifica indivíduos e não mede precisão/F1 final. Os tempos são aproximados: processos dos métodos compartilharam CPU. Não comparar esses números como benchmark isolado.

Próxima etapa recomendada, ainda não executada: analisar a geometria e a resposta dos candidatos no treino, reduzir propostas redundantes/ruído preservando cobertura e só então retreinar cada SVM separadamente. Aumento de candidatos rotulados por quadro não substitui diversidade de participantes.

Verificação: 21 testes passaram; as 135 inferências legadas (45 por família) mantiveram caixas e classes. As 1.602 avaliações de geração (178 × 3 condições × 3 métodos) terminaram. Verificadas a monotonicidade da cobertura e a preservação por hash das entradas e artefatos congelados.

Código alterado: algoritmos/hibridos/{limiarizacao,blobs,watershed}.py; novo apoio recuperacao.py. Novos executor scripts/hibridos/avaliar_propostas.py, testes scripts/testes/test_recuperacao_hibridos.py e gerador analise/relatorio_propostas_hibridas.py. READMEs dos algoritmos e executores atualizados.

PDFs e dados separados em resultados/frame-to-frame/<algoritmo>_hibrido/diagnostico_propostas/. Os rounds e PDFs anteriores não foram alterados.
