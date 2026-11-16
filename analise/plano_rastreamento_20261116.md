# Plano — rastreamento multiobjeto — 16/11/2026

**Autorização:** em 16/11/2026 o pesquisador definiu o escopo final do TCC como
detecção + rastreamento sobre o melhor detector, avaliado com os IDs de
`labels_ftid` (MOTA/IDF1/HOTA), e pediu continuidade até a conclusão. Plano
fixado antes de qualquer execução na base.

## Pergunta e hipóteses

Dado um detector quadro a quadro já congelado, quanto da identidade dos
indivíduos é preservada ao longo do vídeo, e o que limita o resultado: a
detecção ou a associação temporal?

Cada condição acrescenta um fator à anterior (t05 e t06 partem de t03):

| ID | Configuração | Hipótese |
|---|---|---|
| t01 | IoU ≥ 0,30 com a última caixa, sem modelo de movimento, memória 1, confirmação 1 | linha de base |
| t02 | t01 + Kalman de velocidade constante no centro | prever a posição reduz trocas |
| t03 | t02 + memória de 30 quadros | sobreviver a detecções perdidas reduz fragmentação |
| t04 | t03 + confirmação após 3 detecções | atrasar o início remove trajetórias espúrias |
| t05 | t03 com associação por distância entre centros ≤ 10 px no lugar do IoU | o tamanho ruidoso das caixas prejudica o IoU (achado da Etapa A) |
| t06 | t03 + associação em dois estágios por confiança (alta ≥ 0,50), só YOLO | detecções de baixa confiança estendem trajetórias |

Parâmetros fixados a priori por valores usuais da literatura (SORT, ByteTrack),
sem busca: ruídos do Kalman 1,0. O rastreador devolve a caixa da detecção
associada; não interpola quadros sem detecção.

## Entradas

- **Detectores congelados (caixas já salvas, sem nova inferência):** YOLO round0
  e Blobs híbrido, ambos com a calibração de geometria congelada na Etapa A
  (`resultados/geometria_20261116.json`). Só detecções de indivíduos.
- **Oráculo:** as próprias caixas anotadas como detecções. Isola a associação e
  dá o teto do rastreador; não é um sistema candidato.
- **Referência:** `labels_ftid/`, classes 0 e 2. Conferido antes do plano: os
  arquivos coincidem linha a linha com `labels/` nos oito vídeos; sem IDs
  duplicados no mesmo quadro; deslocamento p95 de 1 a 2,3 px por quadro.
  Aglomerados (classe 1) ficam fora da referência, sem região de ignore:
  uma trajetória sobre aglomerado conta como falso positivo, como na detecção.

## Dados e fluxo

Seleção: vídeos 13, 29, 52, 54 (5.850 quadros). Final: 14, 24, 38, 82 (5.910).
Dados historicamente expostos nos ciclos de detecção; o rastreamento ainda
não os tinha usado.

1. Executar as condições nos vídeos de seleção, por detector.
2. **Decisão por detector:** maior HOTA combinado; empate mantém o menor ID.
   Congelar antes de ler o final.
3. Executar todas as condições no final; só a congelada é resultado
   prospectivo, as demais são descritivas.

## Medição

- **Principal:** HOTA (Luiten et al., 2021) com similaridade IoU, média dos
  limiares 0,05–0,95, com DetA, AssA e LocA. Sequências combinadas somando
  detecções e ponderando a associação pelos acertos.
- **Complementares em IoU ≥ 0,50:** MOTA, MOTP, trocas de identidade
  (Bernardin e Stiefelhagen, 2008) e IDF1 (Ristani et al., 2016).
- **Sensibilidade fixa:** as mesmas métricas com distância entre centros
  ≤ 10 px, coerente com a decisão de 16/11/2026 para a detecção.
- Por vídeo e combinado. Contagens somadas antes das métricas.

Implementação própria em `scripts/analise/avaliacao_rastreamento.py`, com
testes sintéticos dos casos do artigo do HOTA (troca de identidade, metade das
detecções perdidas). **Limite:** não foi conferida contra a implementação de
referência TrackEval; a instalação a partir do GitHub foi bloqueada nesta sessão.

## Orçamento e saídas

6 condições × YOLO, 5 × Blobs híbrido, 5 × oráculo, em 11.760 quadros; sem
treino, sem inferência. Uma tentativa; sem ampliar a grade após os resultados.

- Código: `algoritmos/rastreamento/rastreador.py` (só caixas e escores),
  `scripts/rastreamento/executar.py`, `scripts/analise/relatorio_rastreamento.py`.
- Testes: `scripts/testes/test_rastreamento.py`.
- Saídas: `resultados/rastreamento/<fase>/batch__<UTC>/` com trajetórias por
  condição e vídeo, métricas, congelamento e PDF; índice
  `resultados/rastreamento_20261116.json`.
- Se o round1 do YOLO promover outro detector, o rastreador congelado é
  aplicado às novas caixas como contraste separado, sem nova escolha.
