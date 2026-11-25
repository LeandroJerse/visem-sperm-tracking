# Relatório comparativo para a defesa do TCC

23/11/2026. Síntese de evidências existentes, sem novos experimentos.

## Sete sistemas, três famílias

Clássicos: limiarização, Blobs e Watershed. Híbridos: cada método clássico com filtro SVM próprio. Moderno: YOLO11s, com controle e duas variantes no round1. Os três híbridos são independentes. Não há fusão entre famílias. A comparação principal usa as escolhas congeladas de cada sistema.

## Protocolo comum de avaliação

Indivíduos: classes 0 e 2 agrupadas. Pareamento exclusivo, IoU ≥ 0,50. Mesmos quadros, anotações e avaliador. Escolha na seleção, congelamento antes do painel final. Uma troca de subtipo 0/2 com localização correta conta como acerto de indivíduo. Classe 1 é diagnóstico separado. F1 = 2TP/(2TP+FP+FN).

## Participantes e alcance do estudo

Treino: 9 participantes. Validação YOLO: 3. Seleção: 4 participantes. Painel final: outros 4. Todos os vídeos têm exposição histórica. Resultados finais descritivos, sem teste independente. Treino: 11,15,19,21,22,23,35,36,60. Validação: 12,30,47. Seleção: 13,29,52,54. Final: 14,24,38,82. Quadros consecutivos não são amostras independentes.

## Resultados do painel comum

|Sistema|Precisão|Revocação|F1 micro|F1 macro|Pequenos|

|---|---|---|---|---|---|

|YOLO|0,804|0,820|0,812|0,708|0/2936|

|Blobs híbrido|0,811|0,755|0,782|0,767|2/2936|

|Watershed híbrido|0,746|0,513|0,608|0,582|0/2936|

|Watershed clássico|0,575|0,580|0,577|0,549|445/2936|

|Blobs clássico|0,505|0,488|0,497|0,468|27/2936|

|Limiar híbrido|0,584|0,370|0,453|0,459|3/2936|

|Limiar clássico|0,018|0,021|0,020|0,011|0/2936|

## A média por participante muda a liderança

F1 micro: YOLO 0,812 e Blobs híbrido 0,782. F1 macro: YOLO 0,708 e Blobs híbrido 0,767. YOLO supera Blobs híbrido em 2 dos 4 participantes. IC95% exploratório da diferença micro: [−0,200; 0,081]. Micro soma contagens; macro calcula a média dos F1 por participante. O intervalo inclui zero. Não afirmar superioridade estatística ou estabilidade universal.

## O ranking também muda entre painéis

Seleção: Blobs clássico 0,669, YOLO 0,639. Final: YOLO 0,812, Blobs clássico 0,497. Limiarização clássica: 0,257 na seleção e 0,020 no final. A escolha congelada permanece mesmo quando falha. A mudança de ranking evidencia heterogeneidade entre participantes. Seleção é usada na escolha, portanto não é teste independente. Não substituir a escolha por máximos históricos do final.

## Pequenos continuam sendo a principal lacuna

Watershed clássico: 445/2.936 ocorrências localizadas. Blobs clássico: 27/2.936. Blobs híbrido: 2/2.936. YOLO: 0/2.936, apesar do F1 agregado alto. Todos os pequenos finais pertencem ao participante 82. Ocorrências por quadro, não células únicas. 445/2936 corresponde a aproximadamente 15,2%. Cobertura de subtipo não equivale a F1 de subtipo. Não atribuir FP binários a classes que o detector não prevê.

## Calibração melhora a concordância das caixas

Etapa separada, aplicada às predições salvas. YOLO: F1 final 0,812 para 0,866. Blobs híbrido: 0,782 para 0,805. A cobertura final dos pequenos permanece igual. Condições a=1,0, 0,5 e 0,0. Regra anterior exigia aumento de F1 sem reduzir pequenos na seleção. YOLO e Blobs adotaram a=0,5. Não adiciona detecções e não integra o ranking original dos sete sistemas.

## Round1 não promoveu novas candidatas

Seleção: controle 0,639, aumento 0,524, duas classes 0,592. Final: controle 0,812, aumento 0,712, duas classes 0,762. r1c02: 115 épocas. r1c03: 120 épocas. Uma execução por condição, sem novos parâmetros. Melhores épocas 65 e 70. Os contrastes alteram blocos de fatores, não isolam cada componente. O controle foi mantido antes de avaliar as candidatas no final. As três condições têm zero pequenos localizados no final.

## Rastreamento com configurações congeladas

YOLO calibrado + t06: HOTA 0,577, IDF1 0,770. Blobs híbrido calibrado + t05: HOTA 0,495, IDF1 0,642. Oráculo de caixas anotadas + t03: HOTA 0,992. O contraste aponta forte restrição associada à detecção. Oráculo é teto diagnóstico e não concorrente implantável. Há falhas de associação: YOLO produz 369 trajetórias para 232 identidades anotadas. TrackEval conferiu 48 casos, com uma diferença numérica CLEAR na seleção e coincidência no final.

## Comparação justa exige limites explícitos

Clássicos usam parâmetros selecionados. Híbridos usam SVM e 133 quadros de 9 participantes no ciclo recente. YOLO usa pré-treino, 1.312 imagens e 444 de validação. Comparamos sistemas completos, com orçamentos distintos. Não atribuir causalmente a diferença só à arquitetura. Não há benchmark uniforme de tempo, memória ou energia para declarar melhor eficiência. A validação cruzada do YOLO não foi executada.

## Conclusões sustentadas pelos dados

YOLO tem o maior F1 agregado no painel final. Blobs híbrido tem a maior média por participante. Geometria explica parte do erro, sem resolver perdas. Pequenos e generalização permanecem em aberto. Não reivindicar uso clínico. A contribuição é a comparação rastreável, a decomposição de erros e a análise conjunta de detecção e rastreamento. Novos dados e medidas cinemáticas são trabalhos futuros.

### Qual algoritmo foi melhor?

No F1 agregado do painel comum, YOLO11s. Na média por participante, Blobs híbrido. Após calibração, YOLO alcança 0,866, em uma etapa distinta. Não há vencedor universal demonstrado.

### Por que incluir um clássico com F1 de 0,020?

Porque a configuração foi escolhida antes do painel final. Substituí-la pelo máximo observado no final esconderia a falha de transferência e favoreceria retrospectivamente o método.

### A comparação é justa com pré-treino no YOLO?

É comparável quanto aos dados de avaliação e métricas. Os orçamentos e formas de supervisão diferem, portanto a conclusão se refere a sistemas completos, não ao efeito isolado da arquitetura.

### Os resultados mostram generalização?

Não. Os vídeos têm exposição histórica e o painel final possui quatro participantes. A diferença micro YOLO versus Blobs híbrido tem intervalo exploratório que inclui zero.

### Podemos usar isso clinicamente?

O estudo não valida uso clínico nem calcula medidas cinemáticas. Cobertura dos pequenos e preservação de identidades ainda limitam a aplicação.

### Todos os testes foram feitos?

O ciclo autorizado foi encerrado e auditado, incluindo inspeção visual e conferência TrackEval. Validação cruzada do YOLO e teste em participantes inéditos não foram executados. O teste interativo da galeria foi bloqueado pelo ambiente.

- analise/sintese_global_20261028/analise_global.md

- analise/sintese_global_20261028/evidencias.json

- analise/analise_geometria_20261116.md

- analise/analise_rastreamento_20261116.md

- analise/analise_yolo_round1_20261122.md

- analise/conferencia_trackeval_20261122.md