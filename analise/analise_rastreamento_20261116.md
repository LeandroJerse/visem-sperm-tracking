# Rastreamento multiobjeto — resultados — 16/11/2026

Execução do [plano](plano_rastreamento_20261116.md), autorizado em 16/11/2026.
Rastreamento por detecção sobre caixas já salvas; **nenhuma inferência nem
treino**. Plano executável congelado: `scripts/rastreamento/plano.json`.

[PDF seleção](../resultados/rastreamento/selection/batch__20261116T215113184945Z/relatorio.pdf) ·
[PDF final](../resultados/rastreamento/final/batch__20261116T215229953800Z/relatorio.pdf) ·
[auditoria](auditoria_rastreamento_20261116.json) · índice `resultados/rastreamento_20261116.json`.
Trajetórias por condição e vídeo em `<batch>/<detector>/trajetorias_*.csv`.

## Decisão nos vídeos de seleção (13, 29, 52, 54)

| Detector | t01 | t02 | t03 | t04 | t05 | t06 | Congelado |
|---|---:|---:|---:|---:|---:|---:|---|
| YOLO (HOTA) | 0,4631 | 0,4647 | 0,4794 | 0,4800 | 0,4803 | **0,5112** | t06 |
| Blobs híbrido (HOTA) | 0,3488 | 0,3457 | 0,4416 | 0,4420 | **0,4439** | — | t05 |
| Oráculo (HOTA) | 0,9986 | 0,9986 | **0,9988** | 0,9955 | 0,9957 | — | t03 |

## Painel final com as condições congeladas (14, 24, 38, 82)

| Detector | Condição | HOTA | DetA | AssA | LocA | MOTA | IDF1 | Trocas de ID | IDs previstos / anotados |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLO | t06 | **0,5773** | 0,5614 | 0,6086 | 0,7544 | 0,7329 | 0,7701 | 270 | 369 / 232 |
| Blobs híbrido | t05 | **0,4950** | 0,5085 | 0,4947 | 0,7435 | 0,6181 | 0,6416 | 723 | 890 / 232 |
| Oráculo | t03 | 0,9922 | 1,0000 | 0,9844 | 1,0000 | 0,9998 | 0,9874 | 38 | 265 / 232 |

Sensibilidade por centros ≤ 10 px, mesmas condições congeladas:

| Detector | HOTA | DetA | AssA | MOTA | IDF1 | Trocas de ID |
|---|---:|---:|---:|---:|---:|---:|
| YOLO t06 | 0,7516 | 0,7619 | 0,7438 | 0,8452 | 0,8158 | 231 |
| Blobs híbrido t05 | 0,6444 | 0,6921 | 0,6025 | 0,7790 | 0,6924 | 1.211 |

Por vídeo, YOLO t06 (HOTA / MOTA / IDF1): 14: 0,482 / 0,281 / 0,626;
24: 0,584 / 0,768 / 0,783; 38: 0,555 / 0,841 / 0,753; 82: 0,584 / 0,674 / 0,770.

## Leitura crítica

1. **O rastreamento é limitado pela detecção, não pela associação.** Com as
   caixas anotadas como entrada, qualquer condição passa de HOTA 0,99. Os
   indivíduos se deslocam pouco entre quadros (p95 de 1 a 2,3 px), e a
   associação por si só é fácil nesta base.
2. **Memória e segundo estágio por confiança são o que mais ajuda.** No YOLO
   final, a memória de 30 quadros reduz as trajetórias previstas de 2.114 para
   873; o segundo estágio (t06) reduz para 369, corta as trocas de identidade
   de 719 para 270 e eleva AssA de 0,543 para 0,609 e IDF1 de 0,689 para 0,770.
   O ganho vem de não iniciar trajetórias em detecções de baixa confiança.
3. **Kalman isolado não ajudou.** t02 fica igual ou abaixo de t01 nos dois
   detectores; com deslocamentos tão pequenos, prever a posição não acrescenta
   informação. O contraste é de um fator e o resultado é negativo.
4. **Distância entre centros versus IoU (t05 contra t03):** diferença pequena e
   a favor dos centros (YOLO final 0,5468 contra 0,5412; Blobs híbrido 0,4950
   contra 0,4926). A hipótese de que o tamanho ruidoso prejudica a associação
   tem suporte fraco.
5. **A geometria das caixas pesa também aqui.** LocA de 0,75 e a diferença
   entre HOTA por IoU (0,577) e por centros (0,752) repetem o achado da
   detecção. No vídeo 14, MOTA em IoU ≥ 0,50 é 0,281 com IDF1 0,626: há muitos
   falsos positivos de detecção para apenas 7 indivíduos anotados.
6. **Fragmentação residual.** O YOLO t06 produz 369 trajetórias para 232
   indivíduos anotados; o Blobs híbrido, 890. O YOLO é o melhor detector
   também para rastreamento.

## Verificações

- 14 testes sintéticos: rastreador (identidade, memória, confirmação, Kalman
  sobre quadro perdido, centros, dois estágios) e métricas (casos do artigo do
  HOTA para troca de identidade e detecções perdidas, limiar de localização,
  combinação de sequências).
- `labels_ftid` conferido linha a linha contra `labels/` em todos os quadros.
- 128 arquivos de trajetórias com hash igual ao do resumo; as 24 combinações
  detector/vídeo das condições congeladas foram relidas dos CSV e reavaliadas,
  com contagens e HOTA idênticos.
- 2 PDFs, 8 páginas inspecionadas.

## Limitações

- As métricas são de implementação própria e **não foram conferidas contra a
  implementação de referência (TrackEval)**: a instalação a partir do GitHub
  foi bloqueada nesta sessão. A auditoria usa o mesmo código das métricas.
- Parâmetros fixados a priori, sem busca; seis condições.
- Quatro vídeos por painel, já usados nos ciclos de detecção.
- Sem interpolação de quadros sem detecção e sem região de ignore para
  aglomerados.
- Vídeos MP4 com as trajetórias não foram gerados.
- Detector de entrada é o YOLO round0 calibrado. Se o round1 promover outro
  detector, a condição congelada será aplicada às novas caixas como contraste
  separado.
