# Comparação justa dos nove detectores — inventário (E1) e protocolo proposto (E2)

**Data:** 25/11/2026.
**Estado:** E1 concluída (somente leitura). E2 **aprovada integralmente pelo
pesquisador em 25/11/2026** (itens 1–5 abaixo), com autorização para seguir
até o final (E3 execução, E4 relatório, E5 monografia) sem confirmações
intermediárias, salvo desvio do plano.
**Pedido do pesquisador (25/11/2026):** comparação completa e o mais justa
possível entre todos os algoritmos, equalizando o treino quando necessário;
custo computacional não é restrição, desde que usado de forma otimizada.
Depois: atualizar a monografia (título sem previsão de movimento).

## E1 — Inventário de comparabilidade

### Sistemas

| # | Sistema | Aprendizado | Dados usados para ajustar | Ajuste realizado | Pós-processamento congelado |
|---|---|---|---|---|---|
| 1 | Limiar clássico | nenhum | imagens de desenvolvimento e seleção | rounds 0–4 de grade | k1 |
| 2 | Blobs clássico | nenhum | idem | 119 configurações, 5 finalistas | mediana alinhada k9 |
| 3 | Watershed clássico | nenhum | idem | grade própria | k1 |
| 4 | Limiar híbrido | SVM | **133 quadros**, 9 participantes | rounds + ciclo de pequenos | mediana alinhada k7 |
| 5 | Blobs híbrido | SVM | **133 quadros** | idem | máximo k3; geometria a=0,5 (Etapa A) |
| 6 | Watershed híbrido | SVM | **133 quadros** | idem; r4c01 | k1 |
| 7 | YOLO11s r1c01 | rede, pré-treino COCO | **1.312 + 444 quadros** | round0 + round1 (3 condições) | geometria a=0,5 (Etapa A) |
| 8 | Faster R-CNN v2 | rede, pré-treino COCO | 1.312 + 444 | **uma execução**, melhor época 1 de 22 | nenhum |
| 9 | SSDLite-MobileNetV3 | rede, pré-treino COCO | 1.312 + 444 | **uma execução**, 320×320 | nenhum |

Fontes: `analise/sintese_global_20261028/analise_global.md`,
`analise/checkpoint_ampliacao_modernos_20261123.md`,
`analise/analise_geometria_20261116.md`, `analise/analise_pequenos_round1_5_20261019.md`.

### O que já é comum

- Avaliador `scripts/analise/avaliacao_individuos.py` (protocolo v2): indivíduos
  0+2, IoU ≥ 0,50, pareamento exclusivo, contagens somadas.
- Os mesmos painéis: seleção (13, 29, 52, 54; 60 imagens e 5.850 quadros) e
  final (14, 24, 38, 82; 5.910 quadros).
- Escolhas congeladas antes do final; final executado uma vez por sistema.

### Desigualdades que afetam a justiça

1. **Volume de treino:** os híbridos usaram cerca de 10× menos quadros que os
   modernos.
2. **Esforço de ajuste:** clássicos e YOLO passaram por vários rounds; Faster
   R-CNN e SSDLite tiveram uma execução cada, com receita comum não ajustada.
   O melhor checkpoint do Faster R-CNN na época 1 indica receita inadequada
   (taxa de aprendizado possivelmente alta), não limite do modelo.
3. **Pós-processamento:** agregação temporal e calibração geométrica foram
   oferecidas só a alguns sistemas.
4. **Avaliação apoiada em 4 participantes:** o final tem 4 participantes, e
   todos os pequenos estão no 82. Intervalos com n=4 são pouco informativos.
5. **Custo:** latência medida apenas nos três modernos.
6. **Rastreamento:** só sobre YOLO e Blobs híbrido.
7. **Exposição:** seleção e final já foram vistos; nenhum dado é inédito.

## E2 — Protocolo proposto

### Princípio

Cada sistema recebe **o mesmo procedimento**: mesmos participantes de treino,
mesmos quadros, mesmo número de configurações candidatas, mesmo menu de
pós-processamento e mesma regra de escolha, aplicados sem ver os participantes
de teste. A comparação continua sendo entre **sistemas completos**, não uma
ablação de arquitetura.

### Desenho: validação cruzada aninhada por participante

- 20 participantes em **5 dobras de 4**, reutilizando `build_folds` já preparado
  em `scripts/modernos/yolo/validacao_cruzada.py` (seed 42). Duas dobras coincidem
  com os painéis de seleção e final, preservando a continuidade.
- Em cada dobra: 13 participantes de treino, 3 de validação interna, 4 de teste.
  Escolhas (configuração, confiança, pós-processamento, época) somente na
  validação interna. Teste avaliado uma vez por dobra.
- Resultado: cada participante é testado exatamente uma vez → **20 participantes**
  na estimativa, em vez de 4.
- Treino supervisionado (SVM e redes): **os mesmos quadros anotados** dos
  participantes de treino da dobra, para todos. Imagens e anotações originais
  apenas lidas.

### Orçamento de ajuste igual

- **K = 8 configurações candidatas por sistema e por dobra**, definidas antes da
  execução a partir do espaço de parâmetros documentado de cada família
  (clássicos: parâmetros de segmentação; híbridos: propostas + C/γ do SVM;
  redes: taxa de aprendizado, aumento e resolução de entrada dentro do suporte
  oficial). A lista completa fica congelada em JSON antes do primeiro treino.
- Confiança/limiar de decisão: mesma grade fixa para todos os que têm escore.
- Redes: **successive halving** idêntico para as três. As 8 configurações treinam
  até 25 épocas; as 2 melhores na validação interna seguem até 100 épocas com
  paciência 20. Melhor época e confiança escolhidas na validação interna.
- Uma seed por treino; diagnóstico extra: 3 seeds da configuração escolhida na
  dobra do painel final, para medir variância entre treinos.

### Pós-processamento comum

Menu igual para todos, escolhido na validação interna junto com a configuração:
sem pós-processamento; agregação temporal (k ∈ {3, 7}, mediana alinhada);
calibração geométrica (a ∈ {0, 0,5}). Relatar sempre duas trilhas:

- **Bruta:** quadro a quadro, sem agregação nem calibração.
- **Pipeline completo:** com a escolha da validação interna.

### Métricas e incerteza

- Principal: F1 micro de indivíduos (protocolo v2), somando as 5 dobras.
- Complementares: precisão, recall, TP/FP/FN, F1 macro por participante,
  cobertura de pequenos, aglomerados separados, matriz 0/2 quando houver.
- Sensibilidades já aprovadas: IoU ≥ 0,30 e centro ≤ 10 px.
- Incerteza: bootstrap pareado por participante (n=20, 2.000 réplicas, seed 42)
  para todas as diferenças entre pares, mais vitórias por participante.
  Descritivo, sem alegação confirmatória.
- Continuidade: tabela única dos 9 sistemas atuais nos painéis históricos,
  separada da validação cruzada.

### Rastreamento

O mesmo rastreador e a mesma grade de 6 condições do estudo de 16/11 sobre todos
os detectores, escolhendo a condição na validação interna. HOTA, MOTA e IDF1
pelos IDs de `labels_ftid`, com o cálculo já conferido contra TrackEval.

### Custo

Mesma máquina (RTX 4070 Ti): latência por quadro do pipeline inteiro
(incluindo pós-processamento), mediana e p95, CPU e GPU declarados; redes
também em CPU, para paridade com os clássicos. Tempo total de treino e de ajuste.

### Uso otimizado do hardware

GPU dedicada às redes em fila contínua; clássicos e híbridos (CPU) em paralelo
com os treinos. Cache de propostas e de predições por dobra; avaliação a partir
das caixas salvas; retomada de todos os treinos. A duração será medida em um
piloto na dobra 0 antes de projetar o total.

### Saídas propostas (destino a confirmar)

`resultados/comparacao_justa/round0/`, com plano, dobras, configurações, modelos
fora do Git, predições, avaliações, PDF gerado por código, galeria e vídeos.

## Limitações declaradas desde já

- Todos os participantes já foram vistos em algum momento do projeto; o espaço
  de parâmetros das famílias foi definido com esse conhecimento.
- Igualdade de K não equivale a igualdade de custo nem de flexibilidade entre
  famílias.
- Classe 2 rara e concentrada: cobertura de pequenos continuará pouco estável.

## Decisões pendentes do pesquisador

1. Aprovar a validação cruzada aninhada 5×4 como comparação principal.
2. Aprovar K = 8 e successive halving iguais para todos.
3. Aprovar o menu comum de pós-processamento e as duas trilhas.
4. Incluir o rastreamento sobre todos os detectores.
5. Aprovar o destino `resultados/comparacao_justa/round0/`.
