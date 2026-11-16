# Round3: preservar a base ajuda a recuperação, mas não supera o controle

Concluído em06/10/2026. Batch:
`resultados/frame-to-frame/blobs_hibrido/round3/batch__20261006T130958326544Z`.

## Localização e classificação

Regra reafirmada e testada: classes0/2 são indivíduos. Uma caixa pareada por
IoU>=0,50 entre0 e2 conta como TP de localização e erro de classificação.
A matriz original0/2 permanece salva. Aglomerados1 não são indivíduos.

## Comparação LOGO de seleção:133 quadros, nove participantes

| Estratégia | Corte | TP | FP | FN | F1 | Pequenos | Erros0/2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Controle | - | 2168 | 2076 | 797 | 0,601470 | 6/93 | 6 |
| Conjunta | 1,5 | 2283 | 5746 | 682 | 0,415317 | 40/93 | 26 |
| Preservada | 1,5 | 2288 | 5431 | 677 | 0,428304 | 41/93 | 26 |
| Conjunta | 3 | 2216 | 3416 | 749 | 0,515529 | 12/93 | 11 |
| Preservada | 3 | 2215 | 3061 | 750 | 0,537556 | 13/93 | 12 |
| Conjunta | 6 | 2178 | 2416 | 787 | 0,576267 | 6/93 | 8 |
| Preservada | 6 | 2168 | 2076 | 797 | 0,601470 | 6/93 | 6 |

A preservação melhorou F1 contra a abordagem conjunta nos três cortes, mas
nenhuma condição superou o controle. No corte1,5 acrescentou120 TP ao controle,
incluindo ganho líquido de35 pequenos, ao custo de3355 FP adicionais.
No corte3 acrescentou47 TP e985 FP. Corte6 empatou com o controle: não é ganho.

Exemplo da distinção pedida: na preservação corte1,5 foram localizados41 pequenos,
dos quais24 classificados como0 e17 como2. Os24 contam como indivíduos localizados
e erros de classificação. Outros2 normais foram classificados como2: total26
erros0/2 entre2288 pares localizados, sem converter esses26 pares em FN.

Todos os folds aninhados e a seleção final mantiveram r3c01. A regra aninhada
reproduziu F1 0,601470. Painel externo do controle: F1 0,677419, TP462, FP269,
FN171, pequenos0/41. Não houve melhora nova nem promoção; alternativas não
selecionadas não foram avaliadas externamente. Melhor clássico externo permanece
s082 com F1 0,679389. Dados historicamente observados, sem alegação de significância.

## O que mudou e foi conferido

- Novo candidato em `algoritmos/hibridos/blobs_preservacao.py`: base intacta;
  adicionais somente do ramo escuro, classes previstas0/2, NMS0,5 e sem remover base.
- Executor em `scripts/hibridos/executar_round3_blobs_preservacao.py`.
- Testes em `scripts/testes/test_blobs_preservacao.py`:30 testes totais aprovados.
- PDF em código: `scripts/analise/relatorio_round3_blobs_preservacao.py`.
- 90 ajustes reais, compartilhados entre cortes/estratégias, LOGO aninhado.
- Quatro controles OOF reproduzidos; controle externo exato;1064 avaliações OOF
  serializadas e45 externas reconstruídas;45 equivalências de modelo recarregado.
- 3990 verificações de preservação exata das caixas/classes/escores de base.
- Fontes, originais e caches conferidos por hashes; sem alterar modelos históricos.
- 1109 imagens comparativas geradas, reabertas e conferidas; exemplo inspecionado.
- PDF final de quatro páginas conferido; quebra de tabela corrigida sem novo
  treinamento. PDF anterior e versão nova do gerador preservados com hashes
  em `revisao_layout.json` (única revisão de código após o experimento).

## Limite atual e próximo teste proposto

Recuperação ainda traz muitas estruturas negativas. Preservar a base corrigiu
parte da regressão, mas não separou suficientemente indivíduos e artefatos.
O próximo teste deve melhorar essa separação com exemplos negativos mais diversos
e avaliação dos atributos do ramo adicional; a quantidade de detecções sozinha
não resolve. A contribuição da preservação mistura dois componentes explícitos:
SVM original na base e supressão que protege suas caixas. Não atribuir o ganho
exclusivamente a um desses componentes.

Não foram executados novos lotes humanos, outros rounds ou vídeos nesta etapa.
