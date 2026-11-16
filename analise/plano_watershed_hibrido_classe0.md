# Conclusão do watershed híbrido — plano de execução

Autorização: solicitação de Leandro em 18/10/2026 para concluir o watershed,
seguindo os PDFs e o fluxo já discutidos. Apenas esta família será treinada.
Arquitetura: algoritmo em algoritmos/hibridos/watershed_classe0.py; coordenação
em scripts/hibridos/ciclo_watershed_classe0.py e videos_watershed_classe0.py.
O módulo watershed.py anterior e seus resultados permanecem intactos.

Objetivo: F1 estrito da classe0, com IoU0,50 e pareamento exclusivo do avaliador
clássico. Classes1/2 separadas, originais preservados. Não trocar métricas nem
alterar anotações. Propostas sem anotação não são automaticamente fundo seguro.

- [ ] Reavaliar predições salvas do round0 sob classe0, sem treino, em nova saída.
- [ ] Testar SVM binário, bloqueio de mistura de famílias/partições, casos vazios
  e equivalência entre inferência direta e cache. Normalizador dentro dos folds.
- [ ] Round1: estabelecer LOGO de nove participantes para controle multiclasse
  do round0 e candidato binário compacto/linear C1/corte0/NMS0,5.
- [ ] Round2: contraste fatorial da fração de semente0,75/0,5 e área mínima120/60.
  Demais parâmetros da proposta histórica s063 permanecem fixos. A fração muda
  as regiões de sementes; sua redução não garante mais separação ou mais recall.
- [ ] Round3: proposta escolhida internamente; compacto20/HOG308, linear/RBF,
  C0,1/1/10, corte0/NMS0,5. Doze regimes e controle.
- [ ] Round4: melhor regime, cortes -0,5/0/0,5/1/1,5/2 e NMS0,3/0,5/0,7.
- [ ] Round5: três regimes mais promissores do round3 cruzados com cortes/NMS;
  LOGO aninhado para seleção da grade final. Limite450 ajustes reais no ciclo,
  compartilhando modelos por regime/subconjunto. Shortlist exploratória anterior
  continua sendo limitação: não alegar validação imparcial da busca inteira.
- [ ] Treinar controle e dois regimes binários finalistas nos nove participantes.
  Seleção60 imagens e vídeos completos13/29/52/54, congelamento por F1 agregado;
  empate conserva controle. Final14/24/38/82 apenas campeão e controle.
- [ ] Conferir fontes, contagens, decodificação dos MP4, PDFs renderizados e
  reconstrução dos resumos; documentar ganho/perda de recall e diferenças locais.

Dados: manifesto existente,133 quadros de treino,45 de painel externo histórico.
Painel externo somente descritivo após escolha interna; não retroalimenta grade.
Nenhuma revisão humana do Blobs é transferida ao watershed. As novas propostas
exigem novos atributos; caches serão criados com hashes de fontes/configurações.

Rodadas continuam em round1...round5; a reavaliação do round0 fica separada e
não finge ser novo treinamento. Batches preservam tentativas anteriores.
Antes de cada round, salvar condições efetivas, fontes/código por hash e seed42.
Cada round: PDF automático com F1/P/R,TP/FP/FN,classes1/2, parâmetros, gráficos
por participante, interpretação e limites. Imagens das predições salvas com
anotações à esquerda e detecções à direita, filtros por painel/configuração/
vídeo/quadro. Controle e três líderes com todos os quadros; demais configurações
com primeiro quadro de cada participante, cobertura explicitada. Aninhado e
externo têm galerias próprias, sem confusão com OOF.

Execução em Python no ambiente existente, sem instalar dependências, sem commits
e sem alterar os modelos anteriores. Atualizar estado somente com evidência.
