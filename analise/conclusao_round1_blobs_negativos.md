# Round1: os negativos revisados não melhoraram a generalização

Concluído em 06/10/2026. Batch: `resultados/frame-to-frame/blobs_hibrido/round1/batch__20261006T122701922194Z`.

Contraste pareado fixo da recuperação margem6: r1c01 sem mineração e r1c02 com
16 negativos confirmados. Não houve busca de cortes ou parâmetros. Os dois
possíveis indivíduos ficaram fora dos negativos. Não houve promoção.

| Painel | Condição | F1 | Recall | TP | FP | FN | Pequenos |
|---|---|---:|---:|---:|---:|---:|---:|
| LOGO | Sem revisão incorporada | 0,257629 | 0,785835 | 2330 | 12793 | 635 | 75/93 |
| LOGO | Com revisão incorporada | 0,223266 | 0,729174 | 2162 | 14240 | 803 | 74/93 |
| Externo | Sem revisão incorporada | 0,299445 | 0,767773 | 486 | 2127 | 147 | 23/41 |
| Externo | Com revisão incorporada | 0,253850 | 0,755134 | 478 | 2655 | 155 | 20/41 |

LOGO: aumento de 1447 FP e perda de 168 TP. Painel externo: aumento de 528 FP
e perda de 8 TP. O critério de ganho de F1 sem perda de recall/pequenos não foi
atendido. O controle sem recuperação do round0 permanece a referência mantida
(F1 LOGO 0,601470; externo 0,677419); não foi retreinado nesta etapa.

## O que aprendemos

Nos modelos completos, os 16 negativos tinham margem acima do corte de
recuperação antes do retreino; depois, nenhum ficou acima. Margens passaram
de [1,883; 6,089] para [-4,039; -0,323]. Logo, o ajuste aprendeu a rejeitar
esses exemplos de treino, mas piorou nos outros participantes. Essa checagem
é de treino, não comprovação de generalização. Ver `diagnostico_margens_revisadas.json`.

O SVM e seu normalizador são reajustados globalmente: acrescentar negativos
não implica reduzir todas as margens. O pequeno lote foi escolhido no primeiro
quadro de oito participantes. Diversidade insuficiente e deslocamento da
fronteira/corte são hipóteses para investigar, não causas isoladas comprovadas.
Não há evidência aqui de que as decisões humanas estejam incorretas.

Os classificadores de aceitação completos terminaram em 10 e 23 iterações,
abaixo do limite de 20.000. Isso não substitui auditoria de todos os folds.

## Conferências

- 24 testes passaram, incluindo identidade/proveniência, exclusão de suspeitas,
  rejeição de duplicatas e restrição aos participantes de treino.
- 30 ajustes de pipeline: 27 nos folds e três completos.
- Controle reproduziu exatamente o resumo OOF e as predições externas do round0.
- 266 avaliações OOF e 90 externas reconstruídas a partir dos JSON salvos.
- Modelos recarregados equivalentes em 90 inferências externas.
- Fontes e originais conferidos por hashes; revisão recebida preservada.
- PDF automático de quatro páginas renderizado e conferido integralmente.

## Limites e próximo passo proposto

O lote foi selecionado por um modelo que já viu todo o treino, e os dados têm
exposição histórica. Os exemplos do participante avaliado não entram em seu
ajuste, mas a análise é exploratória. Não usamos vídeos finais.

Antes de pedir muitas novas revisões, propor uma comparação controlada de
cortes da recuperação versus retreino, com seleção interna por participante,
preservando o controle sem recuperação. Um lote humano adicional, se necessário,
deve incluir outros quadros e padrões diversos, não apenas maiores margens.
Nenhuma dessas novas etapas foi executada ou autorizada por este relatório.

Arquivos criados: `scripts/hibridos/importar_revisao_blobs.py`,
`scripts/hibridos/executar_round1_blobs_negativos.py`,
`scripts/testes/test_importar_revisao_blobs.py`,
`scripts/analise/relatorio_round1_blobs_negativos.py` e plano desta etapa.
Nenhum detector em `algoritmos/hibridos/` teve comportamento alterado.
