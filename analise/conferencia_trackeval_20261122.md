# Conferência contra TrackEval — 22/11/2026

Trajetórias existentes foram avaliadas pela implementação oficial TrackEval,
commit `12c8791b303e0a0b50f753af204249e622d0281a`, obtida de
https://github.com/JonathonLuiten/TrackEval. Nenhum detector ou rastreador foi
executado; configurações e escolhas congeladas foram mantidas.

## Escopo e resultado

- 48 casos: três condições congeladas (YOLO t06, Blobs híbrido t05 e oráculo
  t03), oito vídeos, duas similaridades (IoU e centros).
- HOTA: diferença absoluta máxima 1,11 × 10⁻¹⁶.
- IDF1: igualdade em todos os casos; trocas de identidade também iguais.
- CLEAR: um pareamento de diferença no Blobs híbrido, seleção, participante
  54. TrackEval conta TP=10.469, FP=30.226, FN=28.854; implementação histórica
  conta TP=10.468, FP=30.227, FN=28.855. Diferença de MOTA: 0,00005086.
- Painel final: métricas e contagens coincidentes dentro da precisão numérica.
  YOLO HOTA=0,577280, MOTA=0,732929, IDF1=0,770062; Blobs híbrido
  HOTA=0,495031; oráculo HOTA=0,992175.

## Causa da diferença

No quadro 1455 do participante 54 existe um par com IoU representada como
`0.49999999999999994`. CLEAR do TrackEval usa `threshold - epsilon`; o
avaliador histórico usa comparação direta com 0,50. Aplicar somente a
convenção numérica da referência na recontagem reproduz suas contagens.
A tolerância diz respeito apenas a CLEAR: Identity na referência mantém
comparação direta; não se deve aplicar epsilon indiscriminadamente a IDF1.
Essa checagem está em `diagnostico_tolerancia_trackeval_20261122.json`.

Não se modificaram o avaliador de produção, a métrica principal de detecção,
as trajetórias ou os resultados históricos para esconder a diferença. HOTA,
usada na escolha congelada, não é afetada por essa discrepância observada.

## Proveniência e limites

- Executor: `scripts/analise/conferir_trackeval.py`.
- Relatório numérico: `conferencia_trackeval_20261122.json`.
- Original de TrackEval sem modificações (`git diff --exit-code` passou).
- Aliases `np.float=float` e `np.int=int` apenas para compatibilidade com
  NumPy recente; nenhuma fórmula da referência alterada.
- Importador opcional BURST avisa ausência de pycocotools; as métricas HOTA,
  CLEAR e Identity importaram e executaram normalmente, sem esse dataset.
- Casos sintéticos de identidade perfeita e divisão de uma identidade
  passaram antes dos dados reais. IoUs também conferidas com a rotina da
  referência; similaridade por centros mantém a definição do projeto.
- A equivalência observada vale para as condições congeladas conferidas,
  não prova equivalência universal de todas as implementações. Não foram
  reavaliadas todas as condições descartadas na seleção.
