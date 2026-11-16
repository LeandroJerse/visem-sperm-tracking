# Execução do ciclo temporal

Plano e desenho: `analise/plano_implementacao_temporal_20261018.md` e
`analise/proposta_agregacao_temporal_20261018.md`. O pesquisador autorizou o ciclo
completo em18/10/2026; originais, referências históricas e partições permanecem
preservados. Não selecionar parâmetros pelos vídeos finais.

## Etapas e comandos

1. `python -m scripts.temporais.ciclo --stop-round 3`: rounds0–3 de seis linhas,
   com referências congeladas. Pula apenas etapas registradas no índice.
2. `python -m scripts.temporais.ciclo_treino`: rounds4–5. Clássicos usam caixas
   salvas; híbridos ajustam modelos distintos por família. Requer round3 completo.
3. `python -m scripts.temporais.painel`: painel histórico e imagens de seleção,
   vídeos de seleção, congelamento e vídeos finais. Requer rounds4–5 completos.
4. `python -m scripts.temporais.auditoria`: reconcilia casos/métricas, regenera
   PDFs e cria folhas de contato. A inspeção visual continua sendo obrigatória;
   renderização automática não equivale a revisão das páginas.

Usar o Python do ambiente `.venv/Scripts/python.exe`. Os comandos executam
trabalho real; não são exemplos de resultados já concluídos. O índice durável
é `resultados/ciclo_temporal_20261018.json`. Falha cria tentativa identificada;
retomar reutiliza apenas caches com identidade conferida, não presume que um
batch incompleto esteja concluído. Não executar dois orquestradores simultâneos.

Os vídeos usam até quatro processos independentes, limitados a um por oito
processadores lógicos. Cada processo limita OpenCV a até quatro threads e BLAS a uma;
cada um dos dois codificadores usa duas threads. Apenas o pai escreve o índice.
Todas as seis escolhas são congeladas antes de iniciar qualquer vídeo final.

## Medição

Objetivo: F1 de localização das classes originais0/2 agrupadas; pareamento
exclusivo, IoU>=0,50, contagens somadas antes das métricas. Troca0/2 localizada
é TP de indivíduo e erro de classificação. Classe1 é diagnóstica, sem mudar GT.
Saída `individual_only` não atribui subtipo; F1 estrito por classe fica N/A.

Rounds1–3: transferência dos modelos congelados, avaliação aparente.
Round4: LOGO por participante; escolha de C/corte nos escores OOF ainda torna
a estimativa selecionada aparente. Round5: LOGO externo/interno, com shortlist
previamente explorada. Não chamar esses dados historicamente expostos de inéditos.

## Organização e recuperação

- Algoritmos em `algoritmos/`; treino, leitura, avaliação e relatórios em `scripts/`.
- Rounds: `<familia>_temporal/roundN/batch__...` e `<familia>_hibrido_temporal/...`.
- Cache de imagens sem perdas em `resultados/conferencia_temporal/cache_imagens`.
  Sua identidade independe da família somente porque os pixels preparados são
  idênticos; modelos e detecções nunca são compartilhados entre famílias.
- PDFs e galerias usam predições salvas; recuperar documentação não repete fit.
- Vídeos completos em `resultados/videos/<linha>/selecao|final/batch__...`,
  com `index.html`, MP4, hashes e quantidade de frames conferida por decodificação.
- Galeria dos vídeos: a cada100quadros e no último. Métricas: todos os quadros.
- Snapshots de fontes ficam fora de resultados, com manifesto em
  `analise/versoes_temporais/`.
