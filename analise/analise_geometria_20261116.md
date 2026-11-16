# Calibração de geometria das caixas — resultados — 16/11/2026

Etapa A da [proposta](proposta_geometria_yolo_20261116.md), autorizada em
16/11/2026. Reavaliação de caixas já salvas; **nenhuma inferência, treino ou
ajuste de modelo**. Plano executável congelado antes da execução:
`scripts/geometria/plano.json` (SHA256 `8f89e07d…a46c`).

[PDF imagens de seleção](../resultados/geometria/selection_images/batch__20261116T212045341329Z/relatorio.pdf) ·
[PDF vídeos de seleção](../resultados/geometria/selection/batch__20261116T212103720441Z/relatorio.pdf) ·
[PDF vídeos finais](../resultados/geometria/final/batch__20261116T212328308496Z/relatorio.pdf) ·
[auditoria](auditoria_geometria_20261116.json) · índice `resultados/geometria_20261116.json`.
Galerias por sistema em `<batch>/<sistema>/imagens/index.html`.

## O que foi testado

`tamanho' = c + a·(tamanho − c)`, centro preservado, recorte na imagem.
`c = 20,0 × 20,0 px`: mediana das medianas das classes 0/2 nos nove
participantes de treino (medianas individuais de 17×16 a 30×31 px). Condições
`a = 1,0` (controle), `0,5` e `0,0`. Só detecções de indivíduos mudam.
Métrica principal: F1 0+2, IoU ≥ 0,50, pareamento exclusivo.

## Decisão nos vídeos de seleção (5.850 quadros)

| Sistema | F1 a=1,0 | F1 a=0,5 | F1 a=0,0 | Pequenos localizados (1,0 / 0,5 / 0,0) | Congelado |
|---|---:|---:|---:|---|---|
| YOLO | 0,6392 | **0,6624** | 0,6260 | 564 / 737 / 853 | a = 0,5 |
| Limiar híbrido | **0,6304** | 0,6302 | 0,5368 | 105 / 1 / 1 | controle |
| Blobs híbrido | 0,5392 | **0,5807** | 0,5815 | 417 / 418 / 409 | a = 0,5 |
| Watershed híbrido | **0,3431** | 0,3608 | 0,3205 | 42 / 3 / 3 | controle |

Regra fixada antes: maior F1 entre `a < 1` acima do controle e sem reduzir os
pequenos localizados; empate mantém o maior `a`. No Blobs híbrido, `a = 0,0`
tem F1 maior, mas perde pequenos (409 < 417). No Watershed híbrido, `a = 0,5`
tem F1 maior, mas os pequenos caem de 42 para 3.

## Painel final com as escolhas congeladas (5.910 quadros)

| Sistema | Condição | TP | FP | FN | Precisão | Recall | F1 | Classe 2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| YOLO | controle | 130.739 | 31.845 | 28.713 | 0,8041 | 0,8199 | 0,8120 | 0/2936 |
| YOLO | **a = 0,5 (congelado)** | 139.470 | 23.114 | 19.982 | 0,8578 | 0,8747 | **0,8662** | 0/2936 |
| Blobs híbrido | controle | 120.460 | 28.163 | 38.992 | 0,8105 | 0,7555 | 0,7820 | 2/2936 |
| Blobs híbrido | **a = 0,5 (congelado)** | 123.956 | 24.667 | 35.496 | 0,8340 | 0,7774 | **0,8047** | 2/2936 |
| Limiar híbrido | **controle (congelado)** | 59.031 | 42.087 | 100.421 | 0,5838 | 0,3702 | **0,4531** | 3/2936 |
| Watershed híbrido | **controle (congelado)** | 81.753 | 27.824 | 77.699 | 0,7461 | 0,5127 | **0,6078** | 0/2936 |

- YOLO: +5,42 pontos; melhora nos quatro participantes (14: 0,499 → 0,701;
  24: 0,859 → 0,885; 38: 0,654 → 0,914; 82: 0,819 → 0,830). IC95% exploratório
  da diferença [0,0201; 0,2446].
- Blobs híbrido: +2,27 pontos; melhora nos quatro participantes. IC95%
  exploratório [0,0079; 0,0302].
- Descritivo, não elegível: no final, `a = 0,0` daria 0,6638 ao Limiar híbrido
  e `a = 0,5` daria 0,6544 ao Watershed híbrido. A regra de proteção dos
  pequenos custou F1 nesses dois sistemas; não foi alterada depois de vista.

## Leitura crítica

1. **A hipótese é sustentada só em parte.** O tamanho das caixas explica uma
   parcela real do erro, mas uma constante única não representa todos os
   participantes. Na seleção, o participante 29 vai de 0,029 para 0,810 no YOLO,
   enquanto o 54 (anotações com mediana 29×29 px) cai de 0,431 para 0,340.
   O ganho agregado na seleção foi de 2,3 pontos, longe do limite superior
   do diagnóstico, que usava a constante do próprio painel.
2. **A capacidade de encontrar o indivíduo não muda.** F1 por centro ≤ 10 px
   do YOLO permanece 0,9190 no final e 0,883 na seleção em todas as condições.
   A calibração só converte parte do erro de geometria em acerto em IoU ≥ 0,50.
3. **A geometria continua sendo o resíduo dominante na seleção.** Com as caixas
   calibradas, 65,7% dos FN do YOLO na seleção ainda têm detecção sobreposta
   com IoU 0,3–0,5; no final, 48,8%. Um oráculo de escala por participante
   chegaria a 0,828 na seleção, o que indica que a escala de anotação por vídeo
   é a variável que falta, não o centro.
4. **Classe 2 não melhora no final** (0/2936 no YOLO). Na seleção o YOLO
   localiza mais pequenos com a calibração (564 → 737), efeito da geometria,
   não de novas detecções.
5. **Classificação do painel final após a etapa**: YOLO 0,866; Blobs híbrido
   0,805; Watershed híbrido 0,608; Limiar híbrido 0,453.

## Verificações

- 14 testes sintéticos de calibração, sensibilidade e regra de decisão; 19 com
  os do round1 do YOLO.
- `a = 1,0` reproduz as contagens registradas dos quatro sistemas nas três
  etapas (TP/FP/FN idênticos aos de `evidencias.json`).
- Anotações de todas as linhas conferidas contra `labels/` originais.
- Recontagem independente (pareador vetorizado) das 36 condições: igual.
- 2.256 imagens comparativas presentes; 3 PDFs, 18 páginas inspecionadas.
- Vídeos MP4 das condições calibradas **não** foram gerados nesta etapa.

## Limitações

- Seleção e final já tinham sido lidos pelo diagnóstico de 16/11/2026 e por
  ciclos anteriores; nada aqui é teste independente. Um ensaio de código
  calculou as 60 imagens de seleção antes do congelamento do plano, sem
  alterar parâmetros.
- Quatro participantes por painel; intervalos descrevem a amostra.
- A constante vem de nove participantes e não foi ajustada; outro conjunto de
  treino daria outro valor.
- Contagens são ocorrências por quadro, sem rastreamento.

## Próximos passos já autorizados

Etapa B em execução: [plano do YOLO round1](plano_yolo_round1_20261116.md),
com r1c02 (mosaic/escala) e r1c03 (duas classes). A calibração poderá ser
aplicada à escolha do round1 como contraste separado. A Etapa C (híbridos)
depende do resíduo medido depois disso; a aceitação científica destas
promoções cabe ao pesquisador.
