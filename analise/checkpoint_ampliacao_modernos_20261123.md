# Checkpoint — ampliação dos modernos (Faster R-CNN, SSDLite-MobileNetV3)

Plano: `analise/plano_ampliacao_modernos_20261123.md`. Autorização do pesquisador
(23/11/2026): tarefas A–D, uma execução por modelo, até 100 épocas e 12 h de GPU
por modelo, incluindo validação. YOLO11s r1c01 como controle sem retreino.
Sem RT-DETR, SAHI, buscas novas ou rastreamento neste ciclo.

## Situação por tarefa (atualizar a cada etapa)

| Tarefa | Situação | Evidência |
|---|---|---|
| A — dados e contratos | implementada, testada, conferida | commit 8814a56; `resultados/modernos/conferencia_torchvision/auditoria_dados_20261123.json` |
| B — adaptadores | implementada, testada | commit 376ba71; pesos COCO em `algoritmos/modernos/<familia>/pretreinados/` (fora do Git) |
| C — treino | executada (24/11): ambos `trained` por paciência | Faster R-CNN `batch__20261124T013328572320Z` (22 épocas, melhor índice 1, F1 val 0,7219, 1 retomada na época 20); SSDLite `batch__20261124T131929727332Z` (26 épocas, melhor índice 5, F1 val 0,3159) |
| D — avaliação/custo/relatório | executada e conferida tecnicamente (24/11); inspeção visual técnica (conferência do pesquisador pendente); monografia atualizada; **deck da defesa não atualizado**; aceite do pesquisador pendente | ver seção abaixo |

## Execução da tarefa D (24/11/2026)

- Correção antes da seleção do SSDLite: `runtime_contract` comparava tupla
  (`size=(320, 320)`) com a lista salva no JSON e recusava o congelamento.
  Normalização JSON em `scripts/modernos/torchvision_detection/avaliar.py`;
  teste novo em `test_comparacao_modernos.py` (falha sem a correção). Como o
  arquivo entra no hash do contrato, as fases de seleção dos dois modelos foram
  refeitas em batches novos, com os mesmos pesos e números idênticos.
  Batches invalidados (preservados, não usados): Faster R-CNN
  `selection_images/batch__20261124T131931996221Z` e
  `selection/batch__20261124T132003069170Z`; SSDLite
  `selection_images/batch__20261124T133928201873Z` (sua seleção falhou).
- Batches válidos: Faster R-CNN imagens `…T134124314534Z` (conf 0,60),
  seleção `…T134153720344Z`, final `…T135132431072Z`; SSDLite imagens
  `…T134738606634Z` (conf 0,15), seleção `…T134800797431Z`, final `…T135927755567Z`.
- Decisão congelada antes do final (`resultados/modernos/comparacao_modernos/round0/congelamento_ciclo.json`):
  YOLO11s mantido. F1 seleção 0,6392 / 0,5907 / 0,1850 (YOLO/FRCNN/SSDLite).
- Final, uma vez, descritivo: 0,8120 / 0,8499 / 0,2052; macro 0,708 / 0,822 / 0,232;
  IC95% exploratório FRCNN−YOLO [0,002; 0,247]. Não altera a escolha.
- Benchmark `benchmark_20261124T140324Z.json` (mediana 43,9 / 54,0 / 16,4 ms).
- Relatório (13 p.), galeria (564 imagens), síntese e tabelas regenerados;
  inspeção em `inspecao_visual_20261124.json`; 16 vídeos decodificados por
  completo (5.850 / 5.910 quadros). 65 testes dos modernos passaram.
- Monografia: método (parágrafo "Detectores modernos adicionais"), seção 5.5,
  síntese, conclusão, resumo/abstract e ameaças atualizados; 4 referências
  conferidas em fonte primária; 77 páginas, sem referências indefinidas.
  Backup: `tmp/backup_monografia_20261124_antes_modernos.zip`.
- Pendente: deck da defesa (`analise/defesa_20261123/`) ainda diz "sete
  sistemas"; o gerador depende de runtime do app Codex. Sem commit.

## Como retomar sem repetir trabalho

1. Ambiente: `.venv-yolo/Scripts/python.exe` (torch 2.9.1+cu128, torchvision 0.24.1+cu128).
2. Treino: ler `execucao.json` do batch de cada família.
   - `running`/`interrupted`/`failed`: retomar com
     `python -m scripts.modernos.torchvision_detection.treinar --model <familia> --resume <batch>`
     (restaura modelo, otimizador, scheduler, paciência, orçamento e RNG; refaz a época parcial com a mesma seed).
   - `trained`: não treinar de novo. Logs em `tmp/torchvision_round0_<familia>_treino.log`.
3. Avaliação, nesta ordem, por família (cada fase exige o congelamento anterior):
   `avaliar --model <f> --phase selection_images --training <batch treino>` →
   `--phase selection --freeze <congelamento.json das imagens>` →
   `avaliar --phase decide --selection faster_rcnn=<batch> --selection ssdlite_mobilenet=<batch>` →
   `--phase final --freeze <congelamento.json da seleção>` (recusa segunda execução final).
4. Custo: `python -m scripts.modernos.torchvision_detection.benchmark` (depois do congelamento do ciclo).
5. Relatório: `python -m scripts.analise.relatorio_comparacao_modernos [--inspection <json>]`;
   tabelas: `python -m scripts.monografia.gerar_tabelas_modernos`.

Saídas: `resultados/modernos/<familia>/round0/r0c01/<fase>/batch__<UTC>/` e
`resultados/modernos/comparacao_modernos/round0/` (decisão, benchmark, síntese, PDF, galeria).
Registro de decisões técnicas: `.superpowers/sdd/plano_ampliacao_modernos_20261123/progress.md` (local)
e `scripts/modernos/torchvision_detection/plano.json`.

## Pendências acadêmicas preservadas

Tratamento das fontes Urbano/SVIA, declaração de uso de IA e leitura/aceite pelo autor e orientador.
