# Plano — YOLO round1 — 16/11/2026

**Autorização:** Etapa B da [proposta](proposta_geometria_yolo_20261116.md),
aprovada pelo pesquisador em 16/11/2026, com treinos executados pelo Claude e
fluxo até o final sem confirmações intermediárias. Não autoriza ajustar pelo
painel final. Plano fixado antes de qualquer treino ou inferência do round1.

## Identidade

Família: modernos/YOLO. Round: `round1`, sucessor do `round0` de 26/10/2026.
Análise anterior: [conclusão do YOLO](conclusao_yolo_20261026.md) e diagnóstico
de 16/11/2026 (seção 1 da proposta).

## Hipóteses e condições

Cada condição difere do round0 em um único fator. O código recusa o treino se
a diferença de configuração não for exatamente a declarada.

| ID | Mudança única | Erro observado que motiva |
|---|---|---|
| r1c01 | nenhuma; pesos do round0, sem novo treino | controle |
| r1c02 | `mosaic=1.0`, `scale=0.5`, `close_mosaic=10` | perda de caixa cai no treino (1,94 → 0,65) e sobe na validação (2,30 → 2,67); melhor época 28/78 |
| r1c03 | dataset derivado de duas classes (0 normal, 2 pequeno); avaliação continua agrupada | 2.925 das 2.936 ocorrências finais de classe 2 sem nenhuma detecção |

Tudo o mais é idêntico ao round0: YOLO11s com o mesmo pré-treino (hash
conferido), 1024 px, batch 4, AdamW lr0 0,001, seed 42, até 300 épocas,
patience 50, sem mixup/copy-paste. O checkpoint `best` usa a validação interna
da biblioteca; a decisão do projeto usa o F1 agrupado.

Em r1c03 a inferência usa NMS agnóstico de classe, para que o mesmo indivíduo
não seja reportado uma vez por classe; rótulos previstos voltam a 0 e 2 e
permitem medir a matriz 0/2. Limite declarado: 912 caixas de classe 2 no
treino (14 identidades) contra 28.269 normais.

## Dados

- Treino: 1.312 imagens dos participantes 11, 15, 19, 21, 22, 23, 35, 36, 60.
  Validação interna: 444 imagens de 12, 30, 47. Mesmos quadros do round0.
- r1c02 usa `resultados/datasets/yolo_individuos/cycle_20261026/` sem alteração.
- r1c03 usa `resultados/datasets/yolo_individuos/cycle_20261116_duas_classes/`,
  derivado das mesmas imagens (hash igual) e dos rótulos originais; classe 1
  continua fora do alvo e sem máscara. Originais preservados.
- Seleção: 13, 29, 52, 54. Final: 14, 24, 38, 82. Dados historicamente expostos;
  o diagnóstico de 16/11/2026 leu seleção e final do round0.

## Fluxo e decisão

1. Treinar r1c02 e r1c03 (um treino cada; falha de treino é registrada, sem
   repetição silenciosa).
2. Por condição: 60 imagens de seleção, grade de confiança do round0
   (0,05–0,70) e mesmo desempate; depois 5.850 quadros dos vídeos de seleção
   com a confiança congelada.
3. **Decisão do round**: a condição de maior F1 agrupado nos vídeos de seleção,
   estritamente acima do controle (0,639231), é promovida; empate mantém o
   controle. Registrada em `resultados/modernos/yolo_round1/congelamento_round1.json`
   antes de qualquer inferência final do round1.
4. Final: 5.910 quadros para todas as condições treinadas; só a escolha
   congelada é resultado prospectivo, as demais são descritivas.
5. A calibração de geometria (Etapa A) pode ser aplicada à escolha do round1
   como contraste separado, sem misturar fatores.

## Orçamento

Dois treinos; 2 × (60 + 5.850 + 5.910) inferências; 16 MP4 comparativos,
galerias e relatório. Sem busca adicional de hiperparâmetros neste round.

## Medição e saídas

Métrica principal: F1 0+2, IoU ≥ 0,50, pareamento exclusivo, avaliador do
projeto. Sensibilidades fixas: IoU ≥ 0,30 e centro ≤ 10 px. Também: TP/FP/FN,
precisão, recall, cobertura das classes 0 e 2, por participante, e matriz 0/2
em r1c03.

- Pesos: `algoritmos/modernos/yolo/modelos/round1/<condição>/batch__<UTC>/`.
- Painéis: `resultados/modernos/yolo_round1/<condição>/<fase>/batch__<UTC>/`.
- Código: `scripts/modernos/yolo/round1.py`, `avaliar_round1.py`,
  `algoritmos/modernos/yolo/detector_classes.py`; arquivos do round0 intactos.
- Testes: `scripts/testes/test_yolo_round1.py`.
- PDF do round gerado por código no fechamento, a partir das saídas salvas.
