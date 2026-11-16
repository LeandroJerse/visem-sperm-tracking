# Fechamento dos pequenos e preparação YOLO

Autorização: 26/10/2026, concluir painel, auditar finais, atualizar documentação
e preparar treinamento executado pelo pesquisador. Sem novo treino nesta sessão.

## Execução e critérios

1. Preservar tentativa parcial Blobs clássico; conferir ausência do processo
   antigo e executar emenda certificada. Reusar os 17 painéis já registrados.
2. Corrigir somente documentação, conferir PDFs e vídeos, executar auditoria
   dos 18 painéis e consolidar métricas sem ajustar parâmetros pelo final.
3. Preparar YOLO11s pré-treinado, uma classe indivíduo (0 e 2). Código de
   inferência em algoritmos/modernos/yolo/; executores em scripts/modernos/yolo/.
   Dataset derivado em resultados/datasets/yolo_individuos/, originais intactos.
4. Fixar participantes do inventário temporal: treino 11,15,19,21,22,23,35,36,60;
   validação 12,30,47; seleção 13,29,52,54; final 14,24,38,82.
   Amostrar deterministicamente treino/validação a cada 10 quadros, incluindo
   último quadro; reduzir redundância temporal sem selecionar pelo desempenho.
   Registrar supervisão adicional em relação às 133 imagens dos híbridos.
5. Escolha técnica inicial: 1024 pixels, batch4, 300 épocas, patience50, seed42,
   workers0 no Windows; sem mosaic/mixup para não reduzir ainda mais os pequenos.
   Melhor checkpoint por validação interna da biblioteca é critério auxiliar;
   confiança selecionada posteriormente pelo F1 agrupado do projeto em seleção.
   Nenhuma escolha usa final. NMS IoU0,70 é diferente do IoU0,50 de avaliação.
6. Rótulos1 não são alvos nem são convertidos em indivíduos. Regiões permanecem
   na imagem e são não-alvos para a perda padrão; não alegar máscara de ignore.
   Predição sobre classe1 sem par com0/2 é FP do indivíduo. Originais0/2
   preservados no avaliador para cobertura por tipo; subtipo não é previsto.
7. Entregar ambiente separado e comando que instala dependências fixadas,
   verifica integridade e treina somente quando o pesquisador executar.
8. Testar conversão, vazamento, hashes e adaptador de coordenadas/avaliação.
   Revisão independente ao final conforme executing-plans.

## Comparação e limites

F1=2TP/(2TP+FP+FN), pareamento exclusivo IoU>=0,50, classes0/2 agrupadas.
Reusar scripts/analise/avaliacao_temporal.py. Comparar em mesmos quadros e
participantes dos painéis, mantendo controles clássicos/híbridos separados.
Dados historicamente expostos; não alegar teste inédito. Treino YOLO usa mais
quadros anotados que os híbridos: comparação de sistemas, não ablação causal.
Hipótese: aprender localização diretamente reduz perdas na geração de propostas;
não presumir ganho. Métricas e exemplos só existirão após treino/inferência.

Referências: https://docs.ultralytics.com/models/yolo11/ ;
https://docs.ultralytics.com/modes/train/ ;
https://docs.ultralytics.com/datasets/detect/ .

## Registro de execução

- Consulta CIM em26/10: nenhum executor Python deste projeto ativo antes da retomada.
- Retomada iniciada via scripts.pequenos.paineis.reuso.continuar;
  log tmp/fechamento_paineis_20261026.log. Não encerrou processos nem apagou parciais.
- Graphiti não disponível no catálogo; decisões registradas neste documento.
- Checkout de pesquisa preservado; sem commits/reorganização de históricos.
- Painel pendente calculado em batch__20261026T183500052565Z,12 MP4.
- 42 páginas (seis finais e seleção Blobs original) e contatos dos84 vídeos
  correspondentes inspecionados; marcas vinculadas aos hashes antes da auditoria.
- Dataset preparado:1312 treino,444 validação. A suposição de rótulos em todos
  os frames amostrados falhou em17 posições. Ruling: excluir explicitamente
  posições sem arquivo, registrando IDs no manifesto; nunca criar fundo vazio.
  Custo: cobertura de treinamento ligeiramente menor, sem mudar originais.
- 10 testes passaram no ambiente YOLO, incluindo integração sintética de
  seleção→métricas→PDF→galeria e teste de correspondência anotação2/previsão0.
- Revisão independente identificou dependências transitivas, ausência de
  proteção do contrato efetivo no congelamento e resume sem proveniência.
  Corrigidas dependências; testes RED→GREEN para contrato e rejeição de resume.
  Ruling: retirar resume nesta entrega, em vez de aceitar checkpoint de outro
  experimento. Custo: retomada segura precisa ser implementada se o treino parar.
- CUDA verificada na RTX4070Ti; pesos oficiais baixados em algoritmos/modernos/
  yolo/pretreinados/; uma inferência sintética passou, sem treino experimental.
- Dependências isoladas em .venv-yolo; versões fixadas no bootstrap e arquivo
  requirements-runtime.txt. Ambiente dos clássicos/híbridos preservado.
- Fechamento concluído: auditoria exit0,18 painéis,144 MP4,3864 imagens,
  108 páginas de PDF,211680 frames codificados. Índice publicado e análise
  consolidada gerada por scripts.analise.revisoes.paineis.concluir_analise.
- Leitores nativos YOLO validaram1312 imagens de treino e444 de validação,
  sem corrupção. Treinamento permanece reservado ao comando do pesquisador.
