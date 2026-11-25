# Retomada do round1 — 22/11/2026

Autorização atual: conferir checkpoints, retomar e fechar o round1 e revisar
a monografia, sem novas buscas de parâmetros. Plano científico mantido:
`plano_yolo_round1_20261116.md`. Não inclui novos folds nesta execução.

## Evidência inicial

- Tentativa r1c02 `batch__20261116T212521413588Z`: CSV até época 112,
  log interrompido na época 113; sem manifesto de conclusão.
- Checkpoints carregados: last época interna 111; best época interna 64;
  ambos têm estado do otimizador. CUDA disponível.
- SHA256 last: `5279a863acb6b89ec9887ba2e7e876e0daaa151d7e013cc35f5845d555245f5a`.
- SHA256 best: `4e2dea048b91a0c5aebe3f2a30967913c99bc34687862abc3c826165c4624957`.
- Código listado no plano, manifesto, fontes e derivados conferidos.
  Torch 2.9.1+cu128, torchvision 0.24.1+cu128 e Ultralytics 8.3.228 iguais.
- Causa externa da interrupção não determinada. Não há evidência de erro
  Python no encerramento abrupto do log.

## Decisões operacionais

1. Copiar o lote interrompido para novo batch e retomar seu last.pt, sem
   modificar os checkpoints originais. Alterar somente caminhos de saída.
2. Restaurar a melhor fitness e época do early stopping (65, índice humano),
   pois Ultralytics 8.3.228 restaura otimizador/EMA/scaler, mas não o contador
   do stopper. Manter patience=50 e teto de 300 épocas.
3. A biblioteca não salva todos os estados aleatórios do processo: a retomada
   não é alegada como equivalente bit a bit a uma execução ininterrupta.
4. Concluir r1c03 no orçamento original; só executar seleção/final quando
   ambas as condições tiverem manifesto de treinamento concluído.
5. Auditar métricas, mídias e PDF; redigir análise e atualizar estado.
6. Revisar capítulos e referências da monografia sem antecipar resultados.

## Verificação e progresso

- Conferência inicial e retomada de r1c02 concluídas; originais preservados.
- Memória Graphiti indisponível nesta sessão; autorização registrada aqui.
- Trabalho no checkout experimental existente para preservar acesso aos
  artefatos ignorados pelo Git; sem commits/push ou migração de diretórios.

## Checkpoint de execução

- Retomada r1c02 concluída com exit 0 no lote `batch__20261122T172615843656Z`.
- Parada na época 115, preservando a melhor época 65 e patience=50.
- Todos os arquivos da tentativa original conferidos por SHA256 após o treino.
- 7 testes passaram (2 da retomada e 5 contratos existentes do round1).
- Revisão independente não encontrou bloqueantes. Limitação de reutilização:
  best.pt pode ser a última época empatada; nesta tentativa a melhor fitness
  ocorre somente na época 65, de modo que o contador restaurado é correto.
- r1c03: dataset e GPU conferidos; treinamento iniciado sequencialmente
  após r1c02, com o plano original. Log: `tmp/yolo_round1_r1c03_20261122.log`.
- Seleção e painel final ainda não executados nesta retomada.

## Fechamento sequencial preparado

- Controlador `scripts/modernos/yolo/fechar_round1.py` aguarda a tentativa
  exata r1c03 `batch__20261122T173338895629Z`. Exige os dois treinos concluídos.
- Executa seleção; confere pesos, painéis e congelamento; somente então
  executa final/PDF. Nenhuma nova grade de parâmetros.
- Auditoria posterior reconta as predições salvas, verifica origens, população
  e os 16 vídeos completos esperados. Marca inspeção visual como pendente.
- Revisão independente identificou dois riscos: freeze antigo antes do final
  e manifesto de mídia incompleto aceito. Ambos corrigidos com testes que
  falharam antes da implementação. Suíte relevante: 11 testes passaram.
- Controlador inicial interrompido antes de qualquer avaliação; ausência do
  processo conferida pelo CIM. Apenas o lock próprio foi removido; estado
  anterior preservado em `fechamento_20261122_antes_correcao.json`.
- Log ativo: `tmp/yolo_round1_fechamento_corrigido_20261122.log`.
- Não iniciar outro controlador. Estado vivo em
  `resultados/modernos/yolo_round1/fechamento_20261122.json`.

## Continuidade autorizada nesta conversa

O pesquisador pediu continuar até fechar o round1, incluindo inspeção visual,
análise e avanço da monografia, sem novas buscas de parâmetros. O treino
r1c03 e o controlador existentes foram mantidos, sem duplicação.

- Capítulo de resultados redigido para os ciclos já concluídos, com seção
  do round1 explicitamente pendente até seus resultados completos.
- Gerador de tabelas do round1 implementado; recusa ciclo incompleto.
- Iniciada conferência de métricas de trajetórias salvas contra TrackEval
  oficial, commit `12c8791b303e0a0b50f753af204249e622d0281a`; sem novo
  rastreamento/inferência. Resultado será preservado separadamente.

- Precisão causal na redação: r1c02 muda três parâmetros do bloco de aumento
  (mosaic, scale, close_mosaic); não é uma ablação isolada de mosaic ou escala.
  r1c03 muda a modelagem em duas classes e usa NMS agnóstico. Planos originais
  e configuração executada preservados; apenas a interpretação foi qualificada.

## Treinamento concluído

- r1c03 encerrou normalmente com exit 0: 120 épocas, melhor época 70,
  paciência 50. Log e máximo único do CSV concordam.
- Pesos: SHA-256 `2355cb21fbaf72b2505d6eb8ce2ac8e41e649b65bc2cfc397afeb26d250a8457`.
- Reconfirmação dos cinco arquivos de código e dos 3.513 artefatos do dataset
  derivado: sem divergência. Tempo registrado nas épocas: 12.007,2 s.
- Controlador iniciou seleção automaticamente. Imagens de r1c02 concluídas;
  vídeos de seleção em execução. Nenhuma decisão do round antecipada.
- Suíte ampliada: 15 testes passaram (retomada, fechamento, round1,
  proteção da monografia contra ciclo incompleto e versão TrackEval).
- Precisão adicional: close_mosaic=10 de r1c02 não foi acionado, pois a
  execução parou antes das dez últimas épocas do limite de 300. O contraste
  efetivamente executado combina mosaic e escala. Nenhum parâmetro mudou.

- Revisão final independente do código (contexto novo): nenhum achado
  acionável. A conclusão dos painéis e a inspeção visual ainda não foram
  atestadas pelo revisor; serão verificadas após a execução.

## Conferência complementar durante o painel final

- Os 15 testes de retomada, round1, fechamento, monografia incompleta e referência TrackEval passaram novamente após as últimas adições aos geradores.
- Revisão independente complementar de proveniência do PDF, sensibilidades, matriz de subtipos e interpretação da seleção: nenhum problema acionável.
- Navegador integrado bloqueou protocolo file; controle nativo do Chrome não conseguiu ativar a janela. Não houve contorno da política. A inspeção segue diretamente sobre os arquivos; teste interativo da galeria não realizado.

## Encerramento técnico

Dois treinos e seis painéis concluídos; controle r1c01 mantido. Auditoria e inspeção visual concluídas, PDF do round de oito páginas e monografia de 69 páginas conferidos. Estado raiz completed_audited, sem aceite acadêmico presumido. Análise consolidada em analise_yolo_round1_20261122.md. Sem novos parâmetros, CV, rastreamento ou commits.
