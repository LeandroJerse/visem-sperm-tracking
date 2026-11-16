# Redesenho dos híbridos: limiarização, blobs e watershed

Data: 04/10/2026. Estado: proposta para revisão; implementação e novas rodadas não iniciadas.

## Objetivo e escopo

Melhorar a detecção de indivíduos (classes 0 e 2 juntas), confrontando três
híbridos com seus clássicos e com a melhor referência clássica nos mesmos
quadros. Executar diagnóstico round0 e desenvolvimento round1 a round5, com
análise e PDF automático em cada rodada. Superar os clássicos é um objetivo
experimental, não uma conclusão antecipada.

Preservar dados originais, protocolos, modelos e resultados anteriores. Não
treinar nos vídeos de seleção ou finais. Não transformar dados anteriormente
observados em um suposto teste inédito. Não incluir rastreamento neste ciclo.

## Diagnóstico confirmado no código e nos documentos

- O SVM atual aprende somente com candidatos pareados e prevê 0, 1 ou 2;
  não aprende rejeição de fundo. Seu macro-F1 interno não mede detecção completa.
- Os sete descritores atuais resumem geometria, intensidade e contraste; não
  descrevem explicitamente a aparência espacial da cabeça.
- Watershed cria sementes por uma fração do máximo de distância de cada
  componente. Essa regra pode unir sementes ou multiplicá-las dependendo da
  máscara. Deve ser comparada com máximos locais controlados.
- Blobs já oferece SimpleBlob, LoG/DoG e ajustes de caixas. Reutilizar isso
  como referência; não apresentar esses recursos existentes como novidades.
- Os PDFs clássicos já têm gráficos. O PDF do híbrido atual contém tabelas
  e imagens de inspeção; o novo relatório deve recuperar os gráficos comparativos.
- Máximos históricos finais: limiarização 0,566796; blobs 0,656233; watershed
  0,587248. São descrições de outros conjuntos, não metas numéricas diretamente
  comparáveis aos 45 quadros da validação do híbrido, nem critérios de ajuste.

Fontes locais: conclusao_limiarizacao.md, conclusao_blobs.md,
analise_videos_final_watershed.md, protocolo_rodadas.md e módulos em
algoritmos/classicos/.

## Alternativas e escolha recomendada

1. **Três geradores específicos + SVM por método, depois combinação opcional.**
   Recomendado: permite corrigir cada gerador e medir sua contribuição;
   compartilha infraestrutura e descritores, mas cada modelo aprende a
   distribuição de candidatos do seu método.
2. Unir todos os candidatos desde o início e usar um SVM único. Pode aumentar
   cobertura, mas dificulta atribuir ganhos e aumenta duplicações e custo.
   Reservar a combinação para uma comparação controlada no round4.
3. Trocar todo o sistema por um detector profundo. É outra frente experimental,
   com custos e requisitos próprios, e não atende à comparação solicitada dos
   três clássicos. Fora deste ciclo.

## Ajustes próprios de cada método

| Método | Hipóteses a testar | Diagnóstico necessário |
|---|---|---|
| Limiarização | Otsu como controle; correção de fundo e contraste local; limiar adaptativo; Sauvola como hipótese; polaridades clara/escura em configurações explícitas; morfologia proporcional à escala das cabeças | Cobertura antes do SVM, perda de pequenos, fragmentação e junção de cabeças |
| Blobs | SimpleBlob como controle; LoG e DoG multiescala; faixa de sigma baseada apenas no treino; polaridade e contraste; calibração de largura/altura da caixa e supressão de duplicatas | Centros corretos com caixa ruim, indivíduos sem pico, escalas rejeitadas e custo |
| Watershed | Máscara do controle versus máscara melhorada; máximos locais com distância mínima ou h-maxima; sementes de blobs como variante; separação conservadora | Quantidade de sementes por objeto, fusão, divisão excessiva e preservação de pequenos |

Não aplicar o mesmo filtro de área aos três métodos: área segmentada e área
estimada por escala não são equivalentes. Sauvola é documentado principalmente
para documentos; a utilidade nesta microscopia precisa ser demonstrada.
Nenhuma técnica consultada garante ganho nesta base.

## Treinamento e amostragem

Manter a separação de participantes existente: treino 11, 15, 19, 21, 22, 23,
35, 36 e 60; validação de desenvolvimento 12, 30 e 47. Seleção 13, 29, 52 e 54
e finais 14, 24, 38 e 82 permanecem fora dos ajustes e desta execução até round5.
Os 45 quadros de validação já foram consultados repetidamente: qualquer
resultado neles será explicitamente de desenvolvimento.

Usar os vídeos anotados do treino como universo disponível, com amostragem
temporal e distribuição por participante. Não usar todos os quadros adjacentes
indiscriminadamente: repetem aparências e podem dominar o treinamento.
Congelar no round0 o manifesto, o espaçamento, o número de quadros por vídeo
e a auditoria das classes. Quadros sem anotação não são negativos.

Comparar crescimentos de amostra aninhados, preservando participantes e
classes, com curvas de aprendizado. Amostras adicionais entram somente no
treino, sem trocar o painel de avaliação entre rodadas. Todas as variantes
comparáveis recebem os mesmos quadros e a mesma política de amostragem.

Treinamento em duas decisões:

1. SVM de aceitação: candidato correspondente a objeto anotado versus
   negativo selecionado. Ambíguos ficam fora da aprendizagem supervisionada.
2. SVM de classe 0/1/2 entre objetos aceitos; relatar localização e classificação
   separadamente, mantendo o avaliador existente. Não exigir evidência de
   classe rara inexistente: registrar insuficiência em vez de trocar folds
   até obter um resultado conveniente.

Para negativos, não usar automaticamente tudo que não foi pareado. Auditar
uma amostra de treino, excluir regiões próximas a quaisquer anotações e
candidatos ambíguos; registrar a hipótese de completude das anotações. Se a
auditoria não sustentar negativos confiáveis, interromper esse treinamento
e apresentar os casos para revisão, sem inventar rótulos. A mineração de
negativos difíceis ocorre exclusivamente dentro do treino de cada fold.

Comparar descritores atuais com descritores de recortes normalizados de cabeça
e contexto: HOG, contraste, gradientes e geometria. Não normalizar atributos
usando validação. Usar Pipeline com StandardScaler ajustado em cada fold.

Comparar SVM linear e RBF com busca pequena e progressiva de C e gamma;
pesos por classe e amostragem por participante são hipóteses controladas.
O SVC RBF tem custo pelo menos quadrático em amostras; medir tempo e memória
em piloto antes de ampliar. Registrar a margem de decisão como score, sem
chamá-la de probabilidade. Calibrar o corte de aceitação no treino com
predições fora do fold, nunca no teste final.

Manter folds explícitos por participante, conferir suporte antes de treinar
e impedir mistura de quadros, recortes ou aumentos do mesmo participante.
O critério de escolha deve incluir a detecção completa fora do fold;
macro-F1 de candidatos pareados será apenas diagnóstico auxiliar.

## Rodadas e decisões

Cada rodada abrange os três métodos, com relatório consolidado e resultados
separados. O manifesto da rodada fixa hipóteses e orçamento antes da execução;
a análise orienta o próximo manifesto sem reescrever resultados anteriores.

| Rodada | Pergunta e saída esperada |
|---|---|
| round0 | Auditoria de dados/negativos, distribuição das classes e escalas, reprodução de referências clássicas, cobertura dos candidatos e custo do piloto; congelar manifestos e folds |
| round1 | Melhorar geração e caixas de cada método; comparar cobertura e falsas propostas antes de atribuir efeito ao SVM |
| round2 | Comparar descritores, SVM linear/RBF e rejeição de fundo; medir detecção completa e curvas precisão-recall |
| round3 | Curvas de aprendizado, amostragem e negativos difíceis; verificar se mais dados úteis melhoram generalização entre participantes |
| round4 | Ablações das melhorias e combinação opcional dos três geradores; avaliar duplicatas, complementaridade e custo |
| round5 | Congelar finalistas de desenvolvimento, repetir verificações de reprodução e produzir comparação consolidada com limitações |

Não avançar silenciosamente diante de dados inconsistentes ou falhas. Um
round sem ganho continua sendo resultado; não aumentar a busca indefinidamente
até obter uma vitória. Parâmetros e número exato de execuções pertencem ao
plano de implementação e aos manifestos, que ainda não foram produzidos.

## Avaliação e estatística

Preservar IoU >= 0,50, pareamento exclusivo e F1 de indivíduos calculado com
TP/FP/FN somados. Aglomerados permanecem separados; reportar recall de pequenos
e confusão 0/2 entre pares encontrados. Não mudar o limiar de IoU para obter ganho.

Referências: configurações clássicas congeladas pela seleção histórica,
incluindo as cinco finalistas de cada família, executadas nos mesmos quadros
do painel. Relatar comparação contra o clássico correspondente e contra o
maior F1 clássico no painel, identificado como máximo observado. Não escolher
novos parâmetros clássicos consultando os resultados finais históricos.

Relatar diferenças de F1 em pontos percentuais, precisão, recall, FP/quadro,
tempo e resultado por participante; cobertura antes/depois de cada etapa
mostra onde os objetos se perdem. Ablações mantêm dados e demais parâmetros.

Proposta estatística para revisão: reamostragem pareada de participantes e
análise de retirada de um participante por vez, nunca bootstrap de quadros
tratados como independentes. Com só três participantes de validação, os
intervalos são exploratórios e instáveis; não declarar superioridade
estatística apenas por um intervalo ou por muitos milhares de caixas.

Sucesso de desenvolvimento: F1 superior ao maior clássico no mesmo painel,
com precisão, recall e cobertura de pequenos explicitados. Qualquer perda
relevante precisa aparecer na conclusão. Generalização exige avaliação
posterior ao congelamento; não será afirmada com base nos rounds.

## Organização, documentação e verificação

- Código novo: algoritmos/hibridos/, com módulos separados de propostas,
  atributos, treinamento e inferência. Preservar código clássico de controle.
- Executores e manifestos: scripts/hibridos/.
- Resultados: resultados/frame-to-frame/hibridos_v2/round0 até round5.
  Dentro de cada round: limiarizacao/, blobs/, watershed/ e relatorio.pdf;
  fusao/ somente quando avaliada. Não usar sufixo de data nos rounds.
- PDF automático: resumo legível, hipóteses, dados e suporte por participante,
  parâmetros, F1/precisão/recall, TP/FP/FN, mapa por vídeo, curvas de aprendizado
  quando aplicáveis, ablações, imagens de acertos/erros e decisão da rodada.
  Manter escalas gráficas comparáveis, denominadores e legendas em português.
- Relatórios gerados dos dados salvos; hashes de entradas, código, modelos,
  configurações e saídas; cache invalidado ao mudar sua proveniência.
- Testes: entrada não modificada, imagem vazia e bordas, pequenos e objetos
  encostados, duplicatas, folds sem vazamento, exclusão de ambíguos, equivalência
  dos controles, contagens do avaliador e reprodutibilidade de inferência.
- PDF: renderizar páginas e inspecionar legibilidade e gráficos. Nenhum número
  ilustrativo pode aparecer como medição experimental.

## Pesquisa consultada e aplicação

Consultada em 04/10/2026; conferir APIs contra as versões instaladas antes de implementar.

- [Limiarização local Niblack/Sauvola](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_niblack_sauvola.html): hipótese para fundo não uniforme, sem comprovação específica nesta base.
- [LoG, DoG e escalas](https://scikit-image.org/docs/stable/auto_examples/features_detection/plot_blob.html): comparação de propostas multiescala.
- [Watershed com marcadores](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_watershed.html): máximos da distância como alternativa às sementes atuais.
- [HOG](https://scikit-image.org/docs/stable/auto_examples/features_detection/plot_hog.html): aparência espacial como hipótese complementar aos sete atributos.
- [Validação por grupos](https://scikit-learn.org/stable/modules/cross_validation.html): isolamento de participantes.
- [Prevenção de vazamento](https://scikit-learn.org/stable/common_pitfalls.html): transformações aprendidas somente no treino.
- [SVC 1.7, custo e parâmetros](https://scikit-learn.org/1.7/modules/generated/sklearn.svm.SVC.html): busca limitada, comparação linear/RBF e planejamento de escala.

## Estado desta etapa

Somente esta proposta foi criada. Código, modelos e experimentos não foram
alterados nesta etapa. A revisão do desenho antecede o plano de implementação
conforme a skill de brainstorming solicitada. Não há resultado novo nem PDF
de rodada nova a apresentar.
