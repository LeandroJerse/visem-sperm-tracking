# Reconstrução e padronização dos híbridos — round0

Executado em 05/10/2026 após o pesquisador informar que apagou `resultados/frame-to-frame/hibridos_v2`. Os modelos e predições desse lote não estão disponíveis; os documentos antigos são evidência histórica, não auditoria dos arquivos apagados. Não foram recriados rounds1–5 fictícios.

## Organização

- Algoritmos independentes: `algoritmos/hibridos/{limiarizacao,blobs,watershed}.py`.
- Treinamento: `algoritmos/hibridos/treinamento.py`; modelos em `algoritmos/hibridos/modelos/<familia>/round0/<batch>/`.
- Executor: `scripts/hibridos/executar_rodada.py`; avaliador e PDF em `analise/`.
- Resultados: `resultados/frame-to-frame/<familia>_hibrido/round0/<batch>/`; sem cópias de código-fonte.
- Nenhum original foi alterado, nenhuma fusão foi executada e nenhum histórico restante foi apagado.

## Por que faltava F1

Os relatórios mais recentes eram diagnósticos de cobertura de propostas e filtragem, sem inferência SVM completa. Cobertura não é F1 de detecção. Agora há um relatório principal por família, com F1, precisão, recall, TP/FP/FN, pequenos, aglomerados, classificação, participantes e tempo. Diagnósticos anteriores permanecem como apoio.

## Metodologia desta reconstrução

133 quadros de nove participantes no treino; 45 quadros dos participantes 12, 30 e 47 no painel exploratório. São 633 ocorrências individuais anotadas, sendo 41 pequenas. Esses dados já foram observados em pesquisas anteriores; este painel não é teste inédito.

Cada família usa uma configuração de propostas histórica preservada em seu diagnóstico. Limiarização usa Sauvola com margem 3; blobs usa o controle s052; watershed usa sua configuração histórica salva no plano. Não foi feita nova busca de segmentação. A comparação mede o pipeline completo, não isola causalmente o efeito da SVM quando o gerador difere do controle.

Duas SVMs por família: aceitação/fundo e classificação 0/1/2. Foram usados 20 atributos compactos e StandardScaler ajustado dentro do treino de cada fold; SVM linear balanceada, C em 0,1/1/10 e cortes −0,5/0/0,5/1. Dois folds fixos por participante: {11,23,36} e {15,19,21,22,35,60}. O maior F1 agregado das predições fora do fold determina C e corte; empate exato conserva a ordem da grade. Reajuste final nos nove participantes. O painel externo não participa dessa escolha.

Propostas ambíguas são excluídas; negativos são regiões homogêneas afastadas das anotações. Essa política reduz, mas não elimina, o risco de tratar objetos não anotados como fundo. Poucos positivos pequenos continuam limitando a classificação e detecção.

Este round0 compacto não reproduz numericamente os modelos apagados: o histórico também investigou HOG, kernel RBF e volumes de treino diferentes. Não se deve comparar os valores novos e antigos como repetição idêntica.

## Comparação medida

| Família | Melhor clássico no painel | F1 clássico | F1 híbrido | Diferença (p.p.) | Pequenos do híbrido |
|---|---|---:|---:|---:|---:|
| limiarizacao | s099 | 0.434174 | 0.577859 | +14.37 | 6/41 |
| blobs | s082 | 0.679389 | 0.626798 | -5.26 | 0/41 |
| watershed | s063 | 0.564964 | 0.584337 | +1.94 | 0/41 |

Limiarização e watershed superam descritivamente os controles de suas famílias; blobs não. Nenhum dos híbridos supera o melhor blobs clássico neste painel. O ganho de limiarização vem acompanhado de 536 falsos positivos; não representa solução pronta. Três participantes e exposição prévia não permitem declarar superioridade geral ou significância estatística.

## PDFs e modelos

- **limiarizacao**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round0/batch__20261005T192847259332Z/relatorio.pdf); [plano](../resultados/frame-to-frame/limiarizacao_hibrido/round0/batch__20261005T192847259332Z/plano.json); [modelo](../algoritmos/hibridos/modelos/limiarizacao/round0/batch__20261005T192847259332Z/model.json).
- **blobs**: [PDF](../resultados/frame-to-frame/blobs_hibrido/round0/batch__20261005T192905562703Z/relatorio.pdf); [plano](../resultados/frame-to-frame/blobs_hibrido/round0/batch__20261005T192905562703Z/plano.json); [modelo](../algoritmos/hibridos/modelos/blobs/round0/batch__20261005T192905562703Z/model.json).
- **watershed**: [PDF](../resultados/frame-to-frame/watershed_hibrido/round0/batch__20261005T192917175282Z/relatorio.pdf); [plano](../resultados/frame-to-frame/watershed_hibrido/round0/batch__20261005T192917175282Z/plano.json); [modelo](../algoritmos/hibridos/modelos/watershed/round0/batch__20261005T192917175282Z/model.json).

## Verificação e continuidade

27 testes passaram. Reavaliadas 810 combinações configuração/quadro a partir de caixas serializadas. A auditoria recarrega os três modelos e reproduz 135 predições; verifica hashes dos 356 arquivos originais e as três páginas de cada PDF. As nove páginas foram renderizadas e inspecionadas visualmente. Evidências em `verificacao_round0_hibridos.json`.

O executor integra o PDF ao fechamento e oferece `--somente-relatorio` sem retreinar. Atualmente aceita somente round0, deliberadamente; a próxima rodada necessita plano próprio derivado das perdas observadas, antes de ampliar a busca. Caminho sugerido: melhorar propostas de pequenos, isolar efeito do gerador/classificador e reduzir falsos positivos no treino. Não houve promoção automática de um modelo nem execução de round1 nesta reconstrução.

Os planos guardam configurações, fontes e hashes do código; não há snapshot de código em resultados. Para reprodução futura é necessário preservar a revisão de código correspondente. Não foi feito commit nesta etapa.
