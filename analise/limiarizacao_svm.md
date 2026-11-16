# Limiarização aprimorada com classificação SVM

Implementação do desenho aprovado em 03/10/2026. Estado: código e testes
sintéticos; nenhum treino, seleção de parâmetros ou avaliação na base real.
O módulo histórico `algoritmos/classicos/limiarizacao.py` permanece inalterado.
Os exemplos ilustram a interface; não são configurações escolhidas
experimentalmente. A execução de experimentos cabe ao pesquisador.

## Pesquisa e decisões

- [OpenCV: limiarização](https://docs.opencv.org/4.13.0/d7/d4d/tutorial_py_thresholding.html):
  a variante adaptativa gaussiana usa limiares locais. Foi adicionada como
  alternativa ao manual/Otsu para investigar iluminação desigual.
  GaussianBlur opcional pode reduzir ruído, mas também apagar estruturas pequenas.
- [OpenCV: top-hat](https://docs.opencv.org/4.13.0/d3/dbe/tutorial_opening_closing_hats.html):
  a correção opcional de fundo subtrai uma abertura morfológica em cinza.
  Para objetos escuros, a imagem é invertida e restaurada após a operação.
  Tamanho inadequado do elemento pode remover estruturas de interesse.
  Esta implementação não é rolling-ball.
- [Scikit-image: rolling-ball](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_rolling_ball.html)
  e [Sauvola](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_niblack_sauvola.html)
  foram examinados como alternativas. Não foram adicionados nesta versão:
  a hipótese inicial pode ser investigada com operações já disponíveis
  no OpenCV, sem multiplicar métodos e parâmetros a selecionar.
- [Scikit-learn: SVC](https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html):
  SVM RBF com `class_weight="balanced"`, sem estimativa de probabilidades.
  C e gamma vêm de uma grade explícita fornecida pelo pesquisador.
- [Prevenção de vazamento](https://scikit-learn.org/stable/common_pitfalls.html):
  StandardScaler é ajustado dentro do Pipeline em cada fold, nunca antes
  da divisão. [StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html)
  mantém grupos separados e tenta preservar proporções de classes.

Essas fontes fundamentam técnicas candidatas. Não demonstram superioridade
nos dados do TCC. O histórico de exposição discutido em
[conclusao_limiarizacao.md](conclusao_limiarizacao.md) continua válido.

## Fluxo e arquivos

`imagem → correção opcional de fundo → suavização opcional → limiar →
abertura/fechamento → componentes → características → área ou SVM`

- `algoritmos/classicos/limiarizacao_hibrida.py`: segmentação, inspeção e
  características; não acessa anotações nem arquivos.
- `algoritmos/classicos/svm_limiarizacao.py`: rotulagem geométrica para treino,
  Pipeline SVM, validação por grupos e persistência.
- `scripts/limiarizacao/hibrido.py`: treino, inferência e comparação em imagens
  identificadas por vídeo/quadro, com saídas em pastas novas.
- `scripts/configuracoes/limiarizacao_svm.exemplo.json`: exemplo de configuração.
- `algoritmos/classicos/requirements-svm.txt`: versões do ambiente testado.
- `scripts/testes/test_limiarizacao_hibrida.py` e
  `scripts/testes/test_pipeline_limiarizacao_svm.py`: testes sintéticos.

O modo `method="base"`, com filtros opcionais em zero, conserva as detecções
do algoritmo histórico. `method="adaptive_gaussian"` usa `window_size` ímpar
e `offset`: o limiar local é a média ponderada menos esse deslocamento.
Não há um único limiar escalar nesse modo: registra-se null.
`base.metodo` e `base.limiar_manual` só governam o modo `base`.

`gaussian_size=0` e `background_size=0` desativam suas operações.
`base.abertura` e `base.fechamento` conservam os parâmetros históricos.
Os filtros de área não foram automaticamente reduzidos para a base real.
O exemplo com área mínima 1 serve para inspecionar todos os componentes.

Cada candidato possui sete características, nesta ordem:
área segmentada; razão maior/menor lado da caixa; ocupação da caixa;
intensidade média; desvio-padrão de intensidade; circularidade; contraste local.
Intensidades são medidas na imagem original em cinza. A circularidade usa
`min(1, 4*pi*area/perimetro²)` com contornos externos e internos; perímetro
zero produz zero. É um descritor discretizado, não uma medida biológica exata.
O contraste usa o fundo da máscara numa vizinhança retangular ampliada por
`contrast_radius`, normalizado por 255 e orientado pela polaridade. Sem pixels
de fundo nessa vizinhança, registra zero. Posição e ID do vídeo não são features.

## Protocolo de treino e comparação

1. Fornecer um manifesto explícito de imagens, anotações YOLO de cinco campos,
   vídeo, quadro, grupo independente e partição. Não há busca automática de dados.
2. Usar como `group_id` o doador/indivíduo quando houver múltiplos vídeos
   da mesma origem. Na ausência desse vínculo, usar o vídeo e documentar a limitação.
3. Gerar candidatos com a configuração que será utilizada na inferência.
4. Atribuir rótulos somente quando há um único par viável em **ambos** os lados
   com IoU >= 0,5, ignorando a classe prevista pelo filtro de área.
   Correspondências múltiplas são ambíguas; ausência de par não é classe de fundo.
   Ambos são registrados e excluídos do treino. Componentes rejeitados por área
   também não treinam a SVM. Anotações sem candidatos continuam sendo perdas na avaliação.
5. Ajustar C/gamma em validação cruzada agrupada **dentro de train**. Todos os
   folds devem conter as três classes no treino e na validação; caso contrário,
   o comando interrompe com diagnóstico. Não há redução silenciosa de folds.
6. O score de busca é macro-F1 de classificação dos candidatos inequivocamente
   pareados. Ele é condicionado a essas correspondências e usado para ajuste;
   não é F1 de detecção nem estimativa independente do desempenho final.
7. Comparar três caminhos no mesmo manifesto externo de validação/teste:
   baseline histórico explícito; segmentação aprimorada + regra de área;
   mesma segmentação aprimorada + SVM. O baseline não é escolhido pelo programa.
8. Reutilizar os avaliadores históricos: indivíduos/aglomerados, cobertura e
   classificação, mais contagens por classe com matching estrito. Agregar
   TP/FP/FN antes de calcular taxas e registrar resultados por vídeo.
   Tempos são de parede, sem I/O; as variantes aprimoradas compartilham o custo
   medido da segmentação. Não constituem benchmark controlado.

Grupos, vídeos, caminhos e quadros duplicados são verificados no manifesto.
Na comparação, grupos/vídeos usados no treino e pixels idênticos aos de treino
são recusados, mesmo se a imagem tiver sido renomeada. Isso não detecta versões
recomprimidas, recortes ou doadores incorretamente identificados pelo usuário.
Registrar `exposure_note` não transforma dados já vistos em teste inédito.
Validação externa usada para escolher segmentação também deixa de ser teste final.

Não há classe de ruído nesta versão. Todo candidato aceito recebe classe 0, 1
ou 2; a SVM não recupera objetos ausentes nem aprende automaticamente a rejeitar FP.
Imagens densas produzem muitos candidatos correlacionados; SVC RBF pode ficar
caro em tempo/memória. A execução é serial e não amostra dados silenciosamente.

## Uso

Na raiz do repositório, instalar as dependências no ambiente virtual:

```powershell
uv pip install --python .venv/Scripts/python.exe -r algoritmos/classicos/requirements-svm.txt
```

O manifesto tem esta estrutura (caminhos relativos ao próprio manifesto).
O exemplo de uma linha ilustra o formato: o treino exige vários grupos,
com todas as classes em cada fold. Escolher e registrar as partições antes
de executar; não copiar IDs de vídeos do histórico sem discutir sua exposição.

```json
{
  "version": 1,
  "exposure_note": "Descrever quais dados já foram examinados e em quais etapas.",
  "samples": [
    {
      "image": "imagens/11_frame_100.jpg",
      "annotation": "anotacoes/11_frame_100.txt",
      "video_id": "11",
      "group_id": "doador-ou-video-11",
      "frame": 100,
      "split": "train"
    }
  ]
}
```

Inspecionar a segmentação sem treinar e sem anotações:

```powershell
.\.venv\Scripts\python.exe -m scripts.limiarizacao.hibrido inspect --image caminho/imagem.png --config scripts/configuracoes/limiarizacao_svm.exemplo.json --out resultados/limiarizacao_svm/inspecao_001
```

Treinar depois de preparar manifesto e configuração. A grade abaixo é apenas
um exemplo de chamada, não uma escolha experimental já executada:

```powershell
.\.venv\Scripts\python.exe -m scripts.limiarizacao.hibrido train --manifest caminho/manifesto.json --config caminho/config.json --c 0.1 1 10 --gamma 0.01 0.1 1 --folds 3 --seed 42 --out resultados/limiarizacao_svm/treino_001
```

Comparar os três caminhos usando um JSON **histórico de parâmetros** como
baseline (formato aceito por `inspecionar_imagem.py`; não um plano de batch):

```powershell
.\.venv\Scripts\python.exe -m scripts.limiarizacao.hibrido compare --manifest caminho/manifesto.json --config caminho/config.json --baseline caminho/baseline.json --model resultados/limiarizacao_svm/treino_001/model --split validation --out resultados/limiarizacao_svm/comparacao_001
```

Para inferência híbrida sem anotações, acrescentar `--model .../model` ao
comando `inspect`. Não há fallback silencioso se modelo e configuração diferirem.
Modelos joblib devem vir de origem local confiável: a checagem SHA-256
detecta corrupção, não torna seguro um pickle recebido de terceiros.

Todas as saídas exigem pasta nova. `execution.json` registra situação,
argumentos, versões, hashes de código/configuração e hashes das saídas.
Treino gera `labels_*.json`, `report.json` e `model/`; comparação gera métricas
por quadro/vídeo e por caminho, além das máscaras; inspeção gera `candidates.csv`,
`deteccoes.csv`, `predicoes.txt`, máscaras intermediárias e imagem processada.
As máscaras mostram perdas antes/depois da morfologia; candidatos descartados
por área permanecem registrados. O escopo atual é imagens de um manifesto,
sem novo executor de MP4, rastreamento ou geração de PDF.

Testes (todos sintéticos):

```powershell
.\.venv\Scripts\python.exe -m unittest scripts.testes.test_limiarizacao_hibrida scripts.testes.test_pipeline_limiarizacao_svm -v
```

## Extração reutilizável, sem treinamento

O comando `extract` lê somente a partição `train` do manifesto e executa
segmentação e pareamento, sem ajustar scaler nem SVM. Deve ser executado
somente após aprovar o manifesto e a configuração. Exemplo de uso futuro:

```powershell
.\.venv\Scripts\python.exe -m scripts.limiarizacao.hibrido extract --manifest caminho/manifesto.json --config caminho/config.json --out resultados/limiarizacao_svm/cache_001
.\.venv\Scripts\python.exe -m scripts.limiarizacao.hibrido train --manifest caminho/manifesto.json --config caminho/config.json --cache resultados/limiarizacao_svm/cache_001 --c 0.1 1 10 --gamma 0.01 0.1 1 --folds 2 --seed 42 --out resultados/limiarizacao_svm/treino_002
```

`features.npz` contém características brutas dos candidatos aceitos pelo filtro
de área, classes e grupos. Classe `-1` significa sem associação inequívoca e
fica fora do treino; não é uma classe de fundo. `cache.json` contém associação
de cada linha ao quadro/componente, contagens de pares por grupo/classe e
proveniência. `labels_*.json` registra também quantidades de anotações e
candidatos descartados por área. Esses descartados não integram a matriz.

O treino verifica hashes dos arquivos de origem, manifesto, código,
configuração, versões NumPy/OpenCV e matriz. Cache incompatível é recusado;
essa integridade não autentica arquivos recebidos de terceiros. Mudar C/gamma
permite reutilização; mudar segmentação exige outra extração. O scaler continua
dentro da validação cruzada, sem normalizar previamente a matriz completa.
Sem `--cache`, `train` extrai e armazena o cache na própria saída antes de treinar.
Com `--cache`, os diagnósticos de extração permanecem na pasta original do cache.

A implementação foi exercitada com dados sintéticos. Ainda não há extração
real, treinamento real ou executor novo que integre todas as etapas aos rounds.
