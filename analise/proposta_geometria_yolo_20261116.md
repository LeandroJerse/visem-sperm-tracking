# Proposta — ciclo de geometria das caixas e round1 do YOLO — 16/11/2026

**Situação: proposta aguardando aprovação do pesquisador. Nada foi executado
além do diagnóstico exploratório descrito abaixo (leitura de caixas salvas e
anotações originais; nenhuma inferência, treino, seleção ou alteração de
resultados).** Numeração de rounds e pastas de saída são decisões pendentes.

## 1. Diagnóstico que motiva a proposta

Pergunta: onde os dois melhores sistemas (YOLO e Blobs híbrido, escolhas
congeladas) perdem F1 de indivíduos 0+2 em IoU ≥ 0,50?

Método: decomposição dos FN/FP das caixas salvas contra `labels/` originais.
O pareamento exploratório reproduziu exatamente os TP registrados (YOLO:
130.739 no final, 80.469 na seleção; Blobs híbrido: 120.460 e 65.065).
Scripts preservados em `tmp/diagnostico_geometria_20261116/`; números abaixo
são exploratórios e devem ser reproduzidos por script versionado na Etapa A.

### 1.1 O erro dominante é geometria da caixa, não perda do indivíduo

| Sistema / painel | F1 IoU≥0,50 | F1 IoU≥0,30 | F1 centro ≤10 px | FN "quase" (IoU 0,3–0,5) | FP "quase" |
|---|---:|---:|---:|---:|---:|
| YOLO final | 0,8120 | 0,9177 | 0,9190 | 64,3% | 62,2% |
| YOLO vídeos de seleção | 0,6392 | 0,8803 | 0,8830 | 71,9% | 65,2% |
| Blobs híbrido final | 0,7820 | 0,8862 | 0,8901 | 51,4% | 59,5% |
| Blobs híbrido seleção | 0,5392 | 0,8053 | 0,8375 | 57,2% | 60,7% |

- Distância mediana entre centros dos pares: 1,5–2,9 px; p90 entre 3,3 e 6,2 px
  (10,6 px no participante 29). Os centros estão corretos.
- A razão largura detectada/anotada varia por participante: YOLO 0,73 (54),
  0,82 (13), 0,83 (24), 1,11 (82), 1,14 (52), 1,24 (14), 1,29 (38), 1,46 (29).
  Cada caixa "quase" custa um FN **e** um FP.
- Casos extremos no YOLO: participante 29, F1 0,029 → 0,817 em IoU≥0,30;
  participante 54, 0,431 → 0,834; participante 38, 0,654 → 0,947.
- Inspeção visual de `14_0.png` (painel final YOLO): as três anotações têm
  detecção centrada na mesma cabeça; duas não pareiam por caixa maior.
- O tamanho anotado da classe 0 também varia entre participantes (medianas de
  17×16 a 31×31 px), sem relação estável com o tamanho previsto.

### 1.2 Limites superiores diagnósticos (usam anotação; não são candidatos)

| Variante sobre as caixas salvas | YOLO final | YOLO seleção | Blobs híb. final | Blobs híb. seleção |
|---|---:|---:|---:|---:|
| Controle (caixas originais) | 0,8120 | 0,6392 | 0,7820 | 0,5392 |
| Tamanho fixo global, centro preservado* | 0,8600 | 0,7859 | 0,8039 | 0,7493 |
| Oráculo: escala por participante | 0,8787 | 0,8318 | 0,8025 | 0,7606 |

\* Constante calculada no próprio painel avaliado; indica apenas o potencial.
A candidata real usa constante dos participantes de treino (Etapa A).

### 1.3 Perdas reais e classe 2

- FN sem nenhuma detecção próxima: 30,3% dos FN do YOLO no final. Nos
  participantes 82 e 52, quase todos são classe 2 (2.925 de 5.930; 2.615 de 2.806).
- A classe 2 não é "caixa pequena": mediana 21×20 px no 82 (classe 0: 19×19);
  32×36 no 54. É morfologia de cabeça. Há 36 identidades de classe 2 na base:
  14 no treino, 6 na validação YOLO, 9 na seleção e 4 no final (todas no 82).
  As 2.936 ocorrências finais são quatro indivíduos.
- FP sem anotação próxima: 24,7% dos FP do YOLO no final; 60,3% no participante
  14 e 73,8% no 52. Podem ser artefatos ou indivíduos não anotados; não há
  como distinguir sem revisão humana.
- Treino do YOLO round0: perda de caixa no treino 1,94 → 0,65; na validação
  2,30 → 2,67; melhor época 28 de 78 (mAP50 0,696; mAP50-95 0,233). A regressão
  de caixa não generalizou entre participantes; sem mosaic e escala 0,2.

### 1.4 Ressalva de exposição

Este diagnóstico leu seleção **e** final. Os dados já eram historicamente
expostos; agora há também conhecimento direto de que a geometria domina o erro
no final. Qualquer ganho da Etapa A no painel final é descritivo, não
confirmação independente. A regra de decisão abaixo fica fixada antes de
calcular a candidata com constante de treino.

## 2. Etapa A — calibração de geometria (sem inferência nem treino)

- **Hipótese:** a convenção de anotação é próxima de caixa de tamanho estável
  centrada na cabeça; o tamanho previsto pelos detectores acompanha a aparência
  e diverge por participante. Aproximar o tamanho de uma constante de treino
  aumenta TP e reduz FP simultaneamente.
- **Mudança única:** `w' = c_w + a·(w − c_w)`, `h' = c_h + a·(h − c_h)`, centro
  preservado, recorte nos limites da imagem. Nenhum outro filtro, NMS ou
  limiar muda.
- **Condições:** `a = 1,0` (controle, caixas idênticas), `a = 0,5`, `a = 0,0`.
- **Constante:** mediana das medianas por participante de treino
  (11, 15, 19, 21, 22, 23, 35, 36, 60), classes 0 e 2, só de `labels/`.
  Valor esperado ≈ 20×20 px; registrar o valor exato e o hash das fontes.
- **Sistemas:** YOLO e os três híbridos, cada um separadamente, a partir das
  predições congeladas já salvas. Clássicos opcionais como contraste descritivo.
- **Dados:** 60 imagens de seleção, 5.850 quadros de seleção, 5.910 finais.
  Mesmo avaliador (`scripts/analise/avaliacao_individuos.py`), rótulos originais.
- **Decisão:** por sistema, promover o `a` de maior F1 0+2 nos vídeos de
  seleção se superar o controle e não reduzir os pequenos localizados; empate
  mantém o controle. Congelar antes de avaliar o final. O pesquisador decide a
  promoção.
- **Orçamento:** 3 condições × 4 sistemas × 11.820 quadros de reavaliação;
  zero inferência, zero ajuste. Encerramento: uma tentativa; sem ampliar a
  grade de `a` depois de ver resultados.
- **Controles:** `a = 1,0` deve reproduzir TP/FP/FN registrados de cada sistema.
- **Saídas:** batch novo por sistema com caixas calibradas, tabelas por
  participante, matriz 0/2, imagens comparativas (anotação à esquerda, detecção
  à direita), PDF gerado por código e registro de proveniência.
- **Código:** módulo de calibração em `algoritmos/` (recebe caixas e
  configuração, sem anotações), executor em `scripts/`, testes sintéticos
  (identidade em `a = 1`, tamanho constante em `a = 0`, recorte, vazio).

## 3. Etapa B — YOLO round1 (exige treino; comando para o pesquisador)

Cada condição muda um fator em relação ao round0. Mesma partição, mesmo
dataset derivado, mesma seleção de confiança nas 60 imagens, mesmo avaliador.

| ID | Mudança única | Hipótese |
|---|---|---|
| r1c01 | nenhum treino; pesos do round0 | controle |
| r1c02 | `mosaic=1.0`, `scale=0.5`, `close_mosaic=10` | sobreajuste da regressão de caixa (1.3) |
| r1c03 | duas classes derivadas (0 normal, 2 pequeno), avaliação agrupada | classe 2 diluída na classe única |

Orçamento: dois treinos (r1c02, r1c03), até 300 épocas, patience 50, como o
round0. Seleção de confiança, vídeos de seleção, congelamento e final seguem o
fluxo já implementado. A Etapa A é aplicada ao vencedor como contraste
separado, sem misturar fatores. Limite declarado: 14 identidades de classe 2
no treino tornam improvável ganho robusto em r1c03; o resultado é informativo
mesmo se negativo.

## 4. Etapa C — híbridos após a Etapa A

Refazer a decomposição 1.1 com as caixas calibradas. Só então decidir se o
resíduo dominante do Blobs híbrido é proposta ausente ou rejeição do SVM, e
planejar um contraste dirigido. Sem compromisso prévio com novos rounds: cinco
ciclos anteriores não melhoraram os pequenos.

## 5. Decisões de protocolo pendentes

1. Métrica principal permanece F1 0+2, IoU ≥ 0,50, pareamento exclusivo.
   Proposta: relatar como sensibilidade pré-registrada F1 em IoU ≥ 0,30 e
   centro ≤ 10 px, para separar "encontrar o indivíduo" de "reproduzir a caixa".
2. Linhagem e destino dos rounds das Etapas A e B.
3. Quem executa os treinos da Etapa B.
4. Validação cruzada agrupada pelos 20 participantes (cinco treinos) como
   estimativa final mais robusta: altera o uso das partições e fica fora desta
   proposta até decisão explícita.

## 5.1 Decisões do pesquisador — 16/11/2026 (registradas após a redação acima)

- **Etapa A autorizada**: implementar e executar, reportando antes de outra etapa.
- **Sensibilidades aprovadas**: F1 em IoU ≥ 0,30 e centro ≤ 10 px como
  diagnósticos fixos nos relatórios novos; métrica principal inalterada.
- **Etapa B**: os treinos serão executados pelo Claude, seguindo o fluxo até o
  final sem confirmações intermediárias. Não autoriza ajustar pelo final.
- **Horizonte**: 2 a 6 semanas antes da escrita.
- Linhagem/destino não foram decididos pelo pesquisador. Adotado, seguindo o
  padrão dos ciclos anteriores: `resultados/geometria/<fase>/batch__<UTC>/`,
  índice `resultados/geometria_20261116.json`, plano executável congelado em
  `scripts/geometria/plano.json`. Sem numeração de rounds: a Etapa A é um
  pós-processamento avaliado em imagens de seleção → vídeos de seleção → final.
- Detalhes fixados no plano executável antes da execução: só detecções de
  indivíduos (rótulos 0/2) são recalibradas, aglomerados previstos ficam
  intactos; entre candidatas empatadas prevalece o maior `a`.
- Um ensaio de código em pasta temporária calculou as 60 imagens de seleção
  antes do congelamento do plano. Nenhum parâmetro foi alterado depois dele; a
  constante 20×20 px e a regra de decisão são as descritas acima.

## 6. O que não está proposto

Alterar rótulos originais, ajustar pelo painel final, fundir famílias, impor
piso de desempenho ou tratar a classe 2 como resolvida.
