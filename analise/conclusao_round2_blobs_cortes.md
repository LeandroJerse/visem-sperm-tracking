# Round2: aumentar o corte não superou o controle

Concluído em 06/10/2026. Batch:
`resultados/frame-to-frame/blobs_hibrido/round2/batch__20261006T124418151252Z`.

Executadas nove condições fixas e seleção LOGO aninhada por participante.
Controle sem recuperação escolhido nos nove folds externos e na seleção final.
Nenhum candidato teve F1 maior que o controle; nenhum modelo foi promovido.

## Resultados LOGO de seleção (133 quadros, nove participantes)

| Regime | Corte recuperação | F1 | Recall | FP | Pequenos |
|---|---:|---:|---:|---:|---:|
| Controle sem recuperação | não se aplica | 0,601470 | 0,731197 | 2076 | 6/93 |
| Recuperação sem mineração | 0 | 0,257629 | 0,785835 | 12793 | 75/93 |
| Recuperação sem mineração | 1,5 | 0,415317 | 0,769983 | 5746 | 40/93 |
| Recuperação sem mineração | 3 | 0,515529 | 0,747386 | 3416 | 12/93 |
| Recuperação sem mineração | 6 | 0,576267 | 0,734570 | 2416 | 6/93 |
| Recuperação com mineração | 0 | 0,223266 | 0,729174 | 14240 | 74/93 |
| Recuperação com mineração | 1,5 | 0,327604 | 0,710287 | 7786 | 40/93 |
| Recuperação com mineração | 3 | 0,445349 | 0,682293 | 4097 | 6/93 |
| Recuperação com mineração | 6 | 0,529365 | 0,674874 | 2594 | 3/93 |

O corte6 sem mineração localizou dez indivíduos a mais que o controle, mas
gerou340 FP a mais e não trouxe ganho líquido nos pequenos. Isso explica o
F1 inferior. A versão com mineração teve F1 menor em todos os cortes pareados.
O efeito não foi corrigido por esta grade de cortes; não extrapolar para todos
os cortes possíveis nem concluir que revisão humana é inútil.

## Avaliação da regra e painel externo

A regra aninhada obteve F1 0,601470, recall0,731197 e6/93 pequenos; corresponde
ao controle porque todos os folds o escolheram. A escolha final reproduziu
F1 externo0,677419, recall0,729858 e0/41 pequenos. Não é uma melhoria nova.
O melhor clássico externo s082 permanece em0,679389.

As alternativas não selecionadas com cortes maiores não foram avaliadas no
painel externo. Foram avaliados a escolha e os controles de corte0. O painel
é historicamente observado e não foi usado para selecionar cortes.

## Auditoria

- 26 testes aprovados, incluindo reutilização de ajustes entre cortes e
  isolamento entre registros, participantes e regimes de treinamento.
- 180 ajustes reais, equivalentes a585 chamadas lógicas do seletor. Cortes de
  inferência compartilham o ajuste por subconjunto/regime, sem misturar grupos.
- 266 registros conferidos por recomputação de propostas, atributos, rótulos,
  anotações e máscaras das decisões humanas.
- Três controles reproduzidos no resumo OOF e nas predições externas.
- 1330 avaliações OOF serializadas reavaliadas (nove condições e regra aninhada).
- 135 avaliações externas reavaliadas e equivalência de modelos recarregados.
- Fontes, originais e entradas conferidos por hashes; arquivos-fonte arquivados.
- PDF automático com cinco páginas renderizadas e inspecionadas integralmente.

Arquivos novos: `scripts/hibridos/cache_ajustes_cortes.py`,
`scripts/hibridos/executar_round2_blobs_cortes.py`,
`scripts/testes/test_cache_ajustes_cortes.py`,
`scripts/analise/relatorio_round2_blobs_cortes.py` e plano desta etapa.
Modelos completos anteriores preservados e reutilizados em novas cópias com
proveniência, sem novos ajustes completos. Nenhum detector foi modificado.

## Próxima etapa proposta, ainda não executada

Quantificar onde se perdem os pequenos e onde entram os falsos positivos por
ramo: proposta, aceitação SVM e supressão. Inspecionar exemplos pareados de
pequenos perdidos versus falsos alarmes mantidos nos mesmos cortes. Isso deve
orientar a escolha de atributos/treinamento e, se necessário, um lote humano
diverso em outros quadros, em vez de ampliar cegamente a grade de cortes.

Dados e recortes têm exposição histórica; o aninhamento não apaga a seleção
adaptativa dos experimentos anteriores. Não há alegação de significância ou
generalização inédita. Sem novos rounds, vídeos, promoção ou exclusão nesta etapa.
