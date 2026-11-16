# YOLO para indivíduos 0 e 2

Primeira referência: YOLO11s pré-treinado, uma classe `individuo`.
Originais preservados. Classe1 não é alvo e não recebe máscara de ignore:
suas regiões permanecem visíveis como não-alvos na perda padrão. Não há tracking.

## Treinar

No PowerShell, na raiz de `my_tcc`:

```powershell
& .\scripts\modernos\yolo\treinar.ps1
```

O comando prepara/confere `.venv-yolo` isolado, dependências fixadas e CUDA,
verifica hashes dos dados e inicia o treino. Nesta preparação o agente executou
apenas `-CheckOnly`, testes e inferência sintética; nenhum treino experimental.
Requer conexão para dependências/pesos faltantes. Configuração: 1024 pixels,
batch4, até300 épocas, patience50, AdamW lr0=0,001, seed42, sem mosaic/mixup.
O nome do lote é novo a cada execução; executar novamente inicia novo treino.
Não há retomada automática de checkpoint nesta versão.

Pesos e registro ficam em `algoritmos/modernos/yolo/modelos/round0/batch__.../`.
Resultado de treino: `treino/weights/best.pt`; `best` usa a validação interna
da biblioteca, não o F1 principal do projeto. Gráficos/logs nativos do treino
ficam junto ao modelo; comparações e documentação ficam em `resultados/modernos/yolo/`.

## Dados

Dataset: `resultados/datasets/yolo_individuos/cycle_20261026/`.
1.312 imagens de treino,444 de validação,amostragem a cada10 frames mais último.
17 posições solicitadas não têm arquivo de anotação e estão explicitamente
excluídas no manifesto; arquivo ausente nunca foi interpretado como fundo vazio.

- Treino:11,15,19,21,22,23,35,36,60.
- Validação:12,30,47.
- Seleção:13,29,52,54.
- Final:14,24,38,82.

Treino/validação usam imagens PNG decodificadas sequencialmente do vídeo;
caixas0/2 tornam-se0 apenas nos arquivos derivados. Coordenadas não mudam.
Os híbridos utilizaram menos imagens supervisionadas; isto é comparação de
sistemas e não uma ablação com orçamento de supervisão igual. Todos estes
participantes já foram expostos historicamente em experimentos do projeto.

## Comparar depois do treinamento

Substitua os caminhos abaixo pelos arquivos reais. Os comandos são sequenciais:

```powershell
$weights = 'algoritmos/modernos/yolo/modelos/round0/batch__.../treino/weights/best.pt'
.venv-yolo/Scripts/python.exe -m scripts.modernos.yolo.avaliar --weights $weights --phase selection_images
# Use o congelamento criado nas imagens para produzir vídeos de seleção:
.venv-yolo/Scripts/python.exe -m scripts.modernos.yolo.avaliar --weights $weights --phase selection --freeze 'resultados/modernos/yolo/selection_images/batch__.../congelamento.json'
# Use o congelamento dos vídeos de seleção para avaliar o final:
.venv-yolo/Scripts/python.exe -m scripts.modernos.yolo.avaliar --weights $weights --phase final --freeze 'resultados/modernos/yolo/selection/batch__.../congelamento.json'
```

Confiança escolhida em60 imagens de seleção, grade0,05–0,70 explícita no código;
empate prefere valor mais próximo de0,25. Vídeos não reajustam esse limiar.
F1 agrupado0/2, IoU>=0,50, pareamento exclusivo, avaliador existente do projeto.
NMS usa IoU0,70; não confundir com o limiar de pareamento.
Comparações leem as seis escolhas clássico/híbrido congeladas, com igualdade
obrigatória de IDs e anotações. Cada painel salva caixas, métricas, PDF, galeria
e MP4 quando a etapa é vídeo. PDF gerado ainda requer inspeção visual antes de
marcar o painel auditado. Nenhum resultado YOLO real existe antes do treinamento.

Contrato de congelamento verifica pesos, inventário, código, versões e
parâmetros de inferência/avaliação. Trocar qualquer um exige nova seleção.
Inferência pública: `algoritmos.modernos.yolo.detector.Detector`.

## Referências técnicas

Fechamento obrigatório dos painéis: após a inferência, executar
`.venv-yolo/Scripts/python.exe -m scripts.analise.yolo_documentacao <lote>`.
Esse passo audita caixas/métricas/população/controles e gera o PDF ampliado com
F1, cobertura0/2, participantes, confiança/incerteza e exemplo rastreável,
sem repetir inferência. Preserva o PDF inicial em documentacao_anterior/.
Inspecionar todas as páginas e contatos de vídeo antes de registrar revisão
visual com scripts.analise.yolo_concluir. Publicação só aceita três etapas
auditadas e a cadeia de congelamento íntegra.

Execução autorizada desta primeira comparação e seus resultados:
[registro](../../../analise/execucao_yolo_selecao_final_20261026.md).

- https://docs.ultralytics.com/models/yolo11/
- https://docs.ultralytics.com/modes/train/
- https://docs.ultralytics.com/datasets/detect/
- https://pytorch.org/get-started/previous-versions/

Versões-base verificadas: Ultralytics8.3.228, PyTorch2.9.1+cu128,
torchvision0.24.1+cu128, Python3.13.3. Demais pacotes em requirements-runtime.txt.
