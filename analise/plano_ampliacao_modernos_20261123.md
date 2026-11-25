# Plano de implementação e avaliação — ampliação dos modernos

> **Para execução futura:** aplicar `superpowers:executing-plans`, tarefa por
> tarefa, e `protocolo-tcc`. As caixas abaixo registram entregas verificáveis.
> Este documento autoriza somente o planejamento solicitado. Não executar
> instalação, download de pesos, inferência ou treinamento nesta etapa.

**Data:** 23/11/2026.
**Estado:** planejado, não implementado, não executado e não aprovado para execução.
**Objetivo:** comparar YOLO11s, Faster R-CNN e SSDLite-MobileNetV3 sob avaliação
comum, explicitando qualidade, cobertura dos pequenos e custo computacional.
**Arquitetura:** dois novos detectores independentes com adaptadores para o
contrato de caixas do projeto. Reutilizar avaliador, partições e artefatos do
YOLO como controle histórico, preservando resultados anteriores.
**Tecnologias propostas:** Python, PyTorch, Torchvision, avaliador local,
geração de PDF e imagens a partir das predições salvas.
**Especificação:** pedido atual do pesquisador e seções 1–6 deste documento.
Não se trata de continuação do round1 do YOLO.

## 1. Escopo e perguntas

| Condição | Modelo proposto | Pergunta |
|---|---|---|
| Controle histórico | YOLO11s, r1c01 mantido | Qual a referência já congelada? |
| FRCNN | `fasterrcnn_resnet50_fpn_v2` | Um detector de dois estágios apresenta outro compromisso entre localização, falsos positivos e pequenos? |
| MobileNet | `ssdlite320_mobilenet_v3_large` | Um detector leve oferece qualidade utilizável com menor latência e memória? |

MobileNet é o extrator de características do SSDLite, não um detector isolado.
YOLO e os dois novos sistemas utilizam componentes convolucionais. Os modelos
foram escolhidos por contraste metodológico, não por promessa de superar YOLO.

RT-DETR, SAHI, recortes, novas resoluções, novas classes, ensembles, novas
calibrações de caixas e novas buscas de hiperparâmetros ficam fora deste plano.
Não incluir um modelo extra porque os dois escolhidos tiveram resultado ruim.
O TCC atual continua válido independentemente do resultado desta extensão.

## 2. Hipóteses e limites da comparação

- **H1:** Faster R-CNN pode alterar o equilíbrio entre precisão e revocação,
  inclusive a cobertura dos pequenos. Medir, sem estabelecer ganho mínimo.
- **H2:** SSDLite-MobileNetV3 pode reduzir custo de inferência, possivelmente
  sacrificando localização de objetos pequenos. O custo deve ser medido no
  mesmo hardware; número de parâmetros não substitui latência.
- **H3:** a liderança pode depender do participante e da agregação micro/macro.
  Relatar ambas mesmo quando contradizem a conclusão agregada.

O YOLO existente usa pré-treino e receita próprios. Os novos modelos também
terão pré-treino, mas não a mesma arquitetura, resolução ou otimização. A
comparação principal é entre **sistemas completos**, não uma ablação causal
de arquitetura nem uma comparação com orçamento idêntico de FLOPs.
Não chamar a extensão de teste independente: seleção e final já foram vistos.
As hipóteses são posteriores ao conhecimento dos resultados anteriores.

## 3. Dados e protocolo de avaliação

- Treino: participantes 11, 15, 19, 21, 22, 23, 35, 36, 60, mesmos 1.312
  quadros do controle YOLO.
- Validação interna: 12, 30, 47, mesmos 444 quadros.
- Seleção: 13, 29, 52, 54; 60 imagens e 5.850 quadros dos vídeos.
- Final: 14, 24, 38, 82; 5.910 quadros. Todos os dados têm exposição histórica.
- Rótulo de treino derivado: uma classe indivíduo para originais 0 e 2.
  Aglomerados 1 não são alvos nem recebem máscara. Preservar rótulos originais
  para avaliação de cobertura e não modificar imagens/anotações de origem.
- No Torchvision, alvo foreground 1 e background 0; o adaptador deve traduzir
  explicitamente a saída para o contrato binário do avaliador local. Isso não
  significa predizer o subtipo normal. Não produzir matriz 0/2 artificial.
- Principal: F1 micro após somar TP/FP/FN, indivíduos 0/2, pareamento exclusivo
  com máxima cardinalidade e depois soma dos IoUs, IoU >= 0,50.
- Complementares: precisão, revocação, F1 macro, resultados por participante,
  cobertura de normais e pequenos, FP e FN. Sensibilidades já acordadas:
  IoU >= 0,30 e distância de centros <= 10 px, apenas como diagnóstico.
- Contagens são ocorrências por quadro, não indivíduos únicos. Cobertura de
  subtipo não equivale a F1 de subtipo. Denominadores nulos permanecem indefinidos.

## 4. Receita proposta e orçamento fechado

Esta é uma proposta inicial a aprovar antes da execução. Antes de treinar,
materializar cada valor em JSON, inclusive defaults das bibliotecas, e registrar
versão, licença, origem e SHA-256 dos pesos. Não usar aliases móveis como
`DEFAULT` sem registrar a enumeração concreta e os pesos efetivamente obtidos.

| Item | FRCNN | SSDLite-MobileNetV3 |
|---|---|---|
| Inicialização | pesos COCO da implementação oficial, cabeça adaptada para 2 classes incluindo background | idem |
| Resolução | transform oficial da receita escolhida, dimensões efetivas registradas | entrada oficial 320×320 |
| Otimizador proposto | SGD, lr 0,005, momentum 0,9, weight decay 0,0005 | idem |
| Batch efetivo proposto | 4 | 4 |
| Épocas máximas | 100 | 100 |
| Scheduler | taxa ×0,1 nas épocas 60 e 80 | idem |
| Parada antecipada | 20 épocas sem melhora do critério interno abaixo | idem |
| Seed | 42 | 42 |
| Aumentos adicionais | nenhum além de flip horizontal com p=0,5 | idem |
| Treino | um por modelo, backbone treinável e política de normalização documentada | idem |

A receita comum proposta simplifica o orçamento, mas pode favorecer um modelo.
Não afirmar que ela otimiza ambos. Normalização de entrada e transformações
internas devem seguir e registrar o contrato oficial de cada implementação.
Não adicionar jitter, multiescala ou aumentos ocultos. O uso de camadas de
normalização congeladas/pretreinadas deve constar no manifesto.

**Escolha de checkpoint:** ao fim de cada época, calcular na validação interna
o F1 micro do projeto para a grade fixa de confiança
`[0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70]`.
Usar o maior F1 da grade somente como critério interno de checkpoint/parada.
Empate mantém a época anterior. Essa escolha difere da validação original do
YOLO e deve aparecer como limitação, não ser escondida.

**Limite de recursos proposto:** até 12 horas de GPU por modelo, incluindo
validação periódica; duas execuções, até 24 horas totais de treino/validação.
Medir tempo real. Interrupção pelo teto gera resultado de orçamento limitado,
com melhor checkpoint até então e razão da parada, não convergência alegada.
Não prometer duração antes de medir. Smoke test técnico: no máximo 20 passos
em dados de treino; pesos descartados, sem escolha de parâmetros por resultado.
Se faltar memória, parar e registrar; não reduzir resolução/batch silenciosamente.
Retomadas preservam estado e tentativa, sem nova seed nem reinício disfarçado.

## 5. Seleção, congelamento e final

1. Na seleção de 60 imagens, aplicar a mesma grade fixa acima ao melhor
   checkpoint de cada modelo. Maior F1 micro escolhe confiança; empate escolhe
   maior confiança. Essa é calibração limitada prevista, não busca aberta.
2. Com confiança congelada, avaliar os 5.850 quadros de seleção. Relatar todos
   os modelos, incluindo falhas e perdas. Escolher eventual candidato de maior
   F1 micro; empate com YOLO mantém o controle. Não impor piso de pequenos novo.
3. Salvar decisão e hashes antes da inferência final. Identificar claramente
   escolha prospectiva neste ciclo e avaliações descritivas posteriores.
4. Avaliar ambos os novos modelos nos 5.910 quadros finais, uma vez, sem reajuste.
   Não substituir a escolha com base nesse ranking.
5. Usar o YOLO sem calibração geométrica como controle principal. Seus números
   calibrados permanecem em seção separada. Não comparar novos modelos crus
   exclusivamente contra YOLO calibrado e chamar isso de ablação de arquitetura.
6. Não executar rastreamento dos novos modelos neste escopo. Eventual ampliação
   exige plano próprio após avaliar se acrescenta contribuição à monografia.

O comparativo final terá nove sistemas principais (sete existentes mais dois),
com tabela adicional restrita aos três modernos. Valores históricos das demais
famílias podem ser reutilizados se hashes e protocolo coincidirem; não refazer
treinos para gerar gráficos.

## 6. Custo e incerteza

**Benchmark proposto, após congelamento:** os mesmos 60 quadros de seleção,
batch 1, mesmo dispositivo, precisão numérica registrada. Dez passagens de
aquecimento e três repetições medidas por modelo. Sincronizar CUDA antes/depois
de cronometrar. Excluir leitura de disco, incluir pré-processamento, transferência,
forward e pós-processamento; registrar exatamente essa fronteira. Nenhuma alteração
da confiança durante o benchmark. YOLO exige nova inferência para medir custo,
mas não novo treinamento; isso depende da autorização futura deste plano.

Relatar mediana e p95 da latência, throughput derivado da duração total medida,
memória CUDA máxima alocada, tamanho dos pesos, hardware e versões. Não confundir
throughput batch 1 com capacidade máxima. Registrar o tempo de treinamento à parte.

Bootstrap pareado exploratório por participante: 2.000 réplicas, seed 42,
diferenças de F1 dos novos modelos contra YOLO. Somar contagens dentro de cada
reamostragem. Com quatro participantes, não usar o intervalo para concluir
superioridade universal. Uma seed de treino não mede variância entre treinos.

## 7. Organização proposta e tarefas de implementação

Novas linhagens: `faster_rcnn/round0` e `ssdlite_mobilenet/round0`. Round0 inclui
integração, conferência e caracterização inicial, sem exigir ganho de F1. Não
renomear o diretório histórico `yolo_round1`. Reexecuções usam novos batches
UTC dentro do mesmo round, com motivo explícito.

### Tarefa A — dados e contratos

Arquivos novos propostos:
`algoritmos/modernos/torchvision_common.py`,
`scripts/modernos/torchvision_detection/dataset.py`,
`scripts/testes/test_torchvision_detection_dataset.py`.

- [ ] Criar testes sintéticos antes do adaptador: imagem vazia, classe 1 isolada,
  agrupamento 0/2, limites das caixas, coordenadas originais após resize e
  proibição de IDs de seleção/final em treino.
- [ ] Implementar leitura e conversão sem escrita nos originais. Inferência
  recebe imagem/configuração/pesos; não recebe anotações.
- [ ] Comparar listas de amostras, hashes e contagens com os manifestos YOLO.
  Auditar qualquer diferença; não completar quadros por amostragem nova.
- [ ] Rodar os testes com o ambiente do projeto e registrar resultados.

### Tarefa B — dois adaptadores independentes

Arquivos novos propostos:
`algoritmos/modernos/faster_rcnn/detector.py`,
`algoritmos/modernos/ssdlite_mobilenet/detector.py`,
`scripts/testes/test_torchvision_detectors.py`.

- [ ] Definir saída comum com caixas XYXY em pixels originais, scores e classe
  indivíduo; documentar a tradução para o avaliador existente.
- [ ] Testar tradução de foreground/background, caixas vazias, saída fora do
  quadro, scores inválidos e exclusividade das detecções após pós-processamento.
- [ ] Registrar limite de detecções por imagem, filtros internos, NMS e piso de
  scores. O piso não pode eliminar candidatos da grade; verificar truncamento
  por top-k em imagens densas antes de interpretar baixa cobertura.
- [ ] Fazer smoke test somente no treino e descartar pesos dessa verificação.
  Congelar versões e configurações completas antes do treino principal.

### Tarefa C — treino e retomada

Arquivos novos propostos:
`scripts/modernos/torchvision_detection/treinar.py`,
`scripts/modernos/torchvision_detection/plano.json`,
`scripts/testes/test_torchvision_training.py`.

- [ ] Materializar as duas receitas, partições, limites e critério de checkpoint.
  Defaults não explicitados na seção 4 devem ser resolvidos pela documentação
  oficial durante a pré-conferência e apresentados antes de iniciar treino.
- [ ] Testar parada, empate, teto de tempo, serialização do otimizador/scheduler
  e retomada sem perda do contador de paciência.
- [ ] Salvar pesos, métricas por época, estados RNG e proveniência em
  `algoritmos/modernos/<familia>/modelos/round0/<condicao>/batch__<UTC>/`.
- [ ] Executar exatamente os dois treinos autorizados futuramente. Registrar
  interrupções e orçamento real; não expandir a receita por desempenho ruim.

### Tarefa D — avaliação, custo e fechamento

Arquivos novos propostos:
`scripts/modernos/torchvision_detection/avaliar.py`,
`scripts/modernos/torchvision_detection/benchmark.py`,
`scripts/analise/relatorio_comparacao_modernos.py`,
`scripts/testes/test_comparacao_modernos.py`.

- [ ] Testar seleção de confiança e empate, congelamento obrigatório antes do
  final, rejeição de arquivo incompleto e reconciliação TP/FP/FN por participante.
- [ ] Reutilizar `scripts/analise/avaliacao_individuos.py`; não criar métrica
  concorrente nem substituir o pareamento por rotina padrão da biblioteca.
- [ ] Executar seleção, congelamento e final conforme seção 5.
- [ ] Salvar caixas, scores, métricas, participantes e manifestos em
  `resultados/modernos/<familia>/round0/<condicao>/<fase>/batch__<UTC>/`.
- [ ] Executar benchmark e bootstrap do plano; conferir que reuso histórico
  não mistura avaliação crua com calibrada.
- [ ] Gerar PDF por código, tabela comparativa e galeria por modelo/vídeo/quadro.
  Anotações à esquerda, detecções à direita, legenda distingue alvo binário e
  subtipos anotados. Gerar vídeos dos oito participantes avaliados por modelo.
- [ ] Inspecionar todas as páginas do PDF e amostras visuais de todos os vídeos,
  incluindo acertos, FP, FN, pequenos e regiões densas. Registrar seleção dos
  quadros e limitar conclusões à inspeção efetivamente realizada.
- [ ] Incorporar resultados à monografia e à defesa somente após auditoria,
  mantendo o histórico das tabelas anteriores e conclusões negativas.

## 8. Foco da revisão e aceite

1. **Mapeamento de classes:** testes da tarefa A/B impedem contar background como
   indivíduo ou afirmar classificação de subtipo não executada.
2. **Escala das caixas:** teste de resize da tarefa A/B impede avaliar em 320×320
   contra anotações 640×480 sem transformação inversa.
3. **Truncamento em cenas densas:** pré-conferência B registra top-k, NMS e limites
   para distinguir ausência de propostas de descarte interno.
4. **Vazamento:** testes A/D e manifesto comprovam a separação de participantes
   e impedem calibrar pelo final, sem negar a exposição histórica.
5. **Retomada e comparação incompleta:** testes C/D impedem restaurar apenas pesos
   ou apresentar um painel parcial como avaliação completa.

- [ ] Dois modelos executados ou falhas explicitamente encerradas e justificadas.
- [ ] Dados, código, pesos, ambiente e configurações rastreáveis.
- [ ] Todas as contagens reconciliadas e escolhas anteriores ao final registradas.
- [ ] Custo, micro/macro, pequenos e variação por participante apresentados.
- [ ] PDFs, imagens, vídeos e inspeção entregues sem refazer treino por documentação.
- [ ] Estado diferencia implementado, testado, executado, conferido e aceito.
- [ ] Nenhum novo parâmetro/modelo introduzido após observar o final.

Condição de encerramento: concluir esse conjunto, mesmo sem melhoria. Falha
técnica não conta como desempenho zero; orçamento interrompido não conta como
treino convergido. Não criar rounds sucessivos automaticamente.

## 9. Fontes e retomada futura

- [Faster R-CNN, documentação oficial](https://docs.pytorch.org/vision/stable/models/faster_rcnn)
- [SSDLite, documentação oficial](https://docs.pytorch.org/vision/stable/models/ssdlite.html)
- [Receitas oficiais de detecção](https://github.com/pytorch/vision/blob/main/references/detection/README.md)
- `analise/estado_pesquisa.md`
- `analise/analise_yolo_round1_20261122.md`
- `analise/sintese_global_20261028/analise_global.md`
- `analise/analise_geometria_20261116.md`

As páginas oficiais foram consultadas na discussão precedente. A compatibilidade
das APIs com o ambiente instalado ainda deve ser conferida na tarefa B; este
plano não afirma instalação nem disponibilidade dos novos modelos.

Para retomar: ler este plano, confirmar autorização de execução e o orçamento
proposto, recuperar o estado vigente e começar pela tarefa A. Não executar
automaticamente comandos de planos anteriores. Commits, push e reorganização
de históricos não fazem parte desta autorização de planejamento.
