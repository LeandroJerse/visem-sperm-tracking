# YOLO round1 — fechamento e análise

**Encerrado e conferido em 22/11/2026. Controle r1c01 mantido; nenhuma candidata promovida.**
O aceite acadêmico pelo pesquisador/orientador permanece distinto do fechamento técnico.

## Escopo e decisão

Continuidade autorizada: concluir o round1, inspecionar imagens/vídeos/PDF,
analisar resultados e avançar a monografia, sem novas buscas de parâmetros.
O plano de 16/11 permanece fixo: r1c01 reutiliza round0; r1c02 altera o bloco
mosaic/escala; r1c03 separa subtipos e usa NMS agnóstico. Não são ablações
que isolam cada fator. A grade de confiança existente foi aplicada conforme
o plano, sem novos valores. Nenhum treino adicional foi iniciado após esses lotes.

A regra é F1 micro de indivíduos 0/2, pareamento exclusivo e IoU >= 0,50 nos
vídeos de seleção. Os três limiares são 0,20; 0,30; 0,40. O congelamento
manteve r1c01 antes de qualquer inferência final das candidatas. SHA-256:
`69a4b3bce16b973eab44ab26fe6b108adf48d23655767741c2469e8555ea1a65`.
Todos os resultados finais são descritivos, pois os dados têm exposição histórica.

## Treinamento e proveniência


- r1c02: tentativa original preservada; retomada em lote novo, 115 épocas
  completas, melhor época 65, parada com paciência 50 restaurada.
- O CSV da retomada reinicia o relógio na época 113: 11.671,5 s da tentativa
  original mais 376,328 s da retomada, total de 12.047,828 s (~3 h 21 min)
  registrado pelas épocas. Esse total não inclui todo o overhead e não é
  benchmark de inferência. Não usar apenas o último campo `time` como custo
  do treinamento completo.
- r1c03: treinamento concluído na tentativa
  `batch__20261122T173338895629Z`: 120 épocas, melhor época 70, parada após
  50 épocas sem melhora. Tempo registrado: 12.007,2 s (~3 h 20 min).
  SHA-256 dos pesos: `2355cb21fbaf72b2505d6eb8ce2ac8e41e649b65bc2cfc397afeb26d250a8457`.
  Conferidos os cinco arquivos de código e os 3.513 artefatos do dataset.
- `close_mosaic=10` em r1c02 programa o desligamento nas dez últimas épocas
  do limite de 300. A parada na época 115 não alcançou esse trecho. Logo,
  os fatores efetivamente alterados foram mosaic e escala, conjuntamente;
  não atribuir efeito a um desligamento que não ocorreu. Conferido no
  `args.yaml` do lote e em `ultralytics/engine/trainer.py` instalado.
- Detalhes de hashes, versões e retomada em `retomada_round1_20261122.md`.


## Imagens de seleção

| Condição | TP | FP | FN | Precisão | Revocação | F1 micro | F1 macro | Pequenos localizados/GT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| r1c01 | 836 | 467 | 424 | 0.641596 | 0.663492 | 0.652361 | 0.498820 | 7/60 |
| r1c02 | 704 | 642 | 556 | 0.523031 | 0.558730 | 0.540292 | 0.454653 | 7/60 |
| r1c03 | 752 | 448 | 508 | 0.626667 | 0.596825 | 0.611382 | 0.453603 | 1/60 |

## Vídeos de seleção

| Condição | TP | FP | FN | Precisão | Revocação | F1 micro | F1 macro | Pequenos localizados/GT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| r1c01 | 80469 | 48040 | 42790 | 0.626174 | 0.652845 | 0.639231 | 0.486676 | 564/5973 |
| r1c02 | 66876 | 64974 | 56383 | 0.507213 | 0.542565 | 0.524294 | 0.452997 | 775/5973 |
| r1c03 | 71256 | 46251 | 52003 | 0.606398 | 0.578100 | 0.591911 | 0.439599 | 25/5973 |

## Vídeos finais

| Condição | TP | FP | FN | Precisão | Revocação | F1 micro | F1 macro | Pequenos localizados/GT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| r1c01 | 130739 | 31845 | 28713 | 0.804132 | 0.819927 | 0.811953 | 0.707772 | 0/2936 |
| r1c02 | 114449 | 47520 | 45003 | 0.706611 | 0.717765 | 0.712144 | 0.709998 | 0/2936 |
| r1c03 | 118726 | 33346 | 40726 | 0.780722 | 0.744588 | 0.762227 | 0.609109 | 0/2936 |

## Interpretação

- r1c02 aumenta a cobertura pequena na seleção (775 contra 564), mas reduz o
  F1 principal. No final melhora os participantes 14 e 38 e piora 24 e 82:
  macro 0,710 próximo do controle 0,708, apesar da queda micro 0,812→0,712.
- r1c03 fica abaixo do controle no final nos quatro participantes. Seu F1
  micro final é 0,762 e macro 0,609. Na seleção, participante 29 tem F1 zero
  mesmo havendo centros visualmente próximos: tamanho das caixas importa.
- Todas as condições têm cobertura final pequena 0/2936, concentrada no
  participante 82. Não confundir F1 agrupado elevado com recuperação da classe 2.
- Matriz r1c03 na seleção: [[71231,0],[18,7]], acurácia condicional 0,999747;
  5948 pequenos sem par ficam fora dessa acurácia. No final, [[118726,0],[0,0]]
  produz acurácia 1,0 exclusivamente entre normais, com cobertura pequena zero.
  r1c01/r1c02 não são classificadores de subtipo: saída 0 significa indivíduo.
- Na grade já executada das imagens, r1c03 localiza somente um pequeno de
  0,05 a 0,50, e nenhum em 0,60/0,70. Predições brutas salvas: quatro caixas
  rotuladas 2 contra 3463 rotuladas 0. A perda não é atribuível só ao corte 0,40.

## Participantes e sensibilidades fixas

| Painel | Condição | F1 por participante | F1 IoU ≥0,30 | F1 centros ≤10 px |
|---|---|---|---:|---:|
| selection | r1c01 | 13: 0.8055; 29: 0.0287; 52: 0.6815; 54: 0.4310 | 0.880303 | 0.882995 |
| selection | r1c02 | 13: 0.6629; 29: 0.2000; 52: 0.6569; 54: 0.2922 | 0.859609 | 0.888953 |
| selection | r1c03 | 13: 0.7261; 29: 0.0000; 52: 0.5853; 54: 0.4469 | 0.887301 | 0.895317 |
| final | r1c01 | 14: 0.4988; 24: 0.8590; 38: 0.6542; 82: 0.8191 | 0.917680 | 0.919028 |
| final | r1c02 | 14: 0.7009; 24: 0.7364; 38: 0.7595; 82: 0.6433 | 0.911509 | 0.918882 |
| final | r1c03 | 14: 0.3085; 24: 0.8244; 38: 0.5363; 82: 0.7672 | 0.911384 | 0.915076 |

As sensibilidades usam as mesmas predições e não substituem a métrica de
promoção. O contraste mostra influência geométrica, sem nova calibração.
Bootstrap pareado final: 2000 reamostragens, seed42, quatro participantes.
IC95% exploratório da diferença micro contra o controle: r1c02
[-0,153448; 0,132498], r1c03 [-0,130785; -0,037075]. O intervalo negativo
para r1c03 é coerente com a queda nos quatro participantes desta amostra;
não estabelece resultado geral nem incorpora variabilidade de treinamento.

## Inspeção visual e integridade

- Seis painéis novos: por candidata, 60 imagens, 5850 quadros de seleção,
  5910 finais. Populações/anotações idênticas ao controle; IDs únicos.
- Pesos, fontes, congelamento e contagens reconferidos. A recontagem usa
  o mesmo avaliador do projeto, não uma implementação independente.
- 16 MP4 novos integralmente decodificados e conferidos por hash/contagem.
- 36 pranchas efetivamente vistas, com 108 amostras condição/painel/quadro.
  Primeira/central/última imagem da galeria para controle e imagens de seleção;
  quadros 0/metade inteira/último dos 16 MP4 novos. Isso não equivale a
  assistir visualmente todos os quadros. As 16 imagens preliminares sobrepõem
  esse escopo e não são somadas como amostras adicionais.
- Pequenos sem detecção em 13/52/54/82; caixas maiores que anotações em 29;
  detecções adicionais e discrepâncias de tamanho próximas a aglomerados.
  r1c03/selection/54/quadro735: previsão azul sem anotação correspondente.
  Não houve revisão nem modificação de rótulos originais.
- Oito páginas do PDF conferidas; legenda órfã corrigida e reconferida.
- Galeria consolidada: 564 imagens e 24 vídeos (inclui oito históricos).
  Todos os caminhos de mídia existem; JavaScript conferido sintaticamente.
  Teste interativo não realizado: navegador integrado bloqueou file e a
  ativação nativa do Chrome falhou. Não houve contorno do bloqueio.
- 15 testes passaram. Revisões independentes sem achados substantivos;
  concordância de legenda corrigida e tabelas regeneradas.

## Entregáveis e continuidade

- `resultados/modernos/yolo_round1/indice.json`: lotes e decisão.
- `resultados/modernos/yolo_round1/relatorio_round1.pdf`: relatório conferido.
- `resultados/modernos/yolo_round1/index.html`: galeria unificada.
- `resultados/modernos/yolo_round1/auditoria_20261122.json`: auditoria consolidada.
- `resultados/modernos/yolo_round1/auditoria_computacional_20261122.json`:
  snapshot antes da inspeção e da correção de layout do PDF.
- `resultados/modernos/yolo_round1/inspecao_visual_20261122/manifesto.json`:
  amostras, fontes, hashes e observações da inspeção.
- `resultados/modernos/yolo_round1/sintese_numerica_20261122.json`:
  números e intervalos extraídos dos resumos registrados.
- `monografia/monografia.pdf`: versão de 69 páginas, com round1 incorporado;
  texto, tabelas, resumo, abstract e conclusão revisados.

Não há novo detector a encaminhar ao rastreador: o controle foi mantido e os
resultados de rastreamento permanecem ligados ao mesmo detector calibrado.
TrackEval foi conferido em 48 casos históricos, com ressalva numérica de um
pareamento CLEAR na seleção, registrada separadamente. CV YOLO não executada.
Próximo foco: leitura integral pelo autor/orientador, confirmação editorial e
conferência integral das duas referências sinalizadas; não abrir novo ajuste
experimental para perseguir o painel final.
