# Watershed: avaliação final em vídeos

Preparação autorizada e concluída em 03/10/2026, após a
[análise dos vídeos de seleção](analise_videos_selecao_watershed.md).
**Execução autorizada e concluída em 03/10/2026**, no batch
`batch__20261003T173630992371Z`: 29.550 avaliações e vinte MP4s.
A [análise final](analise_videos_final_watershed.md) registra a auditoria e
as conclusões. Não é necessário repetir a execução. As seções abaixo
preservam o plano e as conferências da preparação, anteriores à execução.

## Configurações e dados congelados

Mantidas **s063, s064, s061, s062 e s098**, na ordem aprovada, com os mesmos
parâmetros completos, caixas, classes e critérios. O
[plano JSON](../scripts/watershed/videos/plano_final.json) conserva suas
identidades e vincula as seleções em imagens e vídeos por quarenta fontes.
O ranking final não promove automaticamente uma vencedora nem orienta novos
ajustes neste protocolo.

| Vídeo | Quadros, índice inicial zero | FPS | Resolução |
|---|---:|---:|---|
| 14 | 1.470 | 49 | 640 × 480 |
| 24 | 1.470 | 49 | 640 × 480 |
| 38 | 1.470 | 49 | 640 × 480 |
| 82 | 1.500 | 50 | 640 × 480 |

Total: **5.910 quadros por configuração**, **29.550 avaliações** e
**vinte MP4 comparativos**. Do plano final de limiarização são reutilizados
somente os arquivos, anotações, metadados e referências de alinhamento;
não são herdados seus parâmetros ou resultados.

## Executar

No PowerShell, na raiz do projeto, utilizando o ambiente isolado preparado:

```powershell
& ".\.venv\Scripts\python.exe" ".\scripts\watershed\executar_videos.py" --etapa final
```

Não é necessário repetir desenvolvimento ou seleção. Para conferir apenas
arquivos, parâmetros, versões e metadados, sem detectar ou decodificar quadros:

```powershell
& ".\.venv\Scripts\python.exe" ".\scripts\watershed\executar_videos.py" --etapa final --conferir
```

Esse segundo comando já passou. Ele não cria resultados finais.
O alinhamento temporal e a decodificação integral serão verificados na execução.

O ambiente `.venv/` usa Python **3.13.3**, NumPy **2.3.3**, OpenCV **4.13.0**,
SciPy **1.16.2**, scikit-image **0.26.0** e ReportLab **4.5.1**. As versões
do detector correspondem às registradas na seleção; divergências interrompem
a conferência. O Python global foi preservado. Para reconstruir o ambiente:

```powershell
& "C:\Python313\python.exe" -m venv .venv
uv pip install --python .venv/Scripts/python.exe numpy==2.3.3 opencv-python==4.13.0.92 scipy==1.16.2 scikit-image==0.26.0 reportlab==4.5.1
```

Os pacotes adicionais usados nos testes e na renderização da prévia estão
registrados em `relatorios/preparacao_final_watershed_20261003/conferencia.json`.

## Protocolo preservado

Antes da primeira detecção, conferir todos os quadros dos quatro vídeos,
FPS, dimensões e alinhamento MAE com cinco JPEGs de referência por vídeo.
O índice esperado deve ser o mínimo único; não há correção automática de
deslocamento. Hashes de pixels garantem a mesma entrada às cinco configurações.

Anotação ausente, hash divergente, sequência incompleta ou alinhamento ambíguo
interrompem a execução e preservam seu registro. Anotação existente vazia é
válida. Vídeos, imagens e anotações originais não são alterados.

F1 principal: **localização de indivíduos das classes 0 e 2 juntas**,
somando TP, FP e FN antes do cálculo. Pareamento exclusivo com IoU mínimo
0,50, maximizando quantidade de pares e, depois, soma de IoUs. Trocas 0/2
são erros de classificação separados, sem desfazer a localização. Aglomerados
são avaliados à parte. Permanecem cobertura por classe, precisão, recall,
acurácia condicional, resultados por vídeo, valores sem casos e empates exatos.

As limitações observadas para pequenos e para a extensão das regiões fazem
parte do resultado do método; não serão corrigidas com base nos vídeos finais.
A partição denominada final não implica dados historicamente inéditos.
O histórico em `master` e `../my_tcc_historico_20260914/` permanece relevante.
Quadros consecutivos são dependentes; não há rastreamento, contagem de
indivíduos únicos, trajetórias ou velocidades nesta etapa.

## Saídas e PDF

```text
resultados/videos/watershed/final/batch__<UTC>/
  plano.json, execucao.json, codigo.zip
  ranking.csv, resumo_configuracoes.csv, resumo_por_video.csv
  relatorio.json
  origens/                         40 cópias de procedência
  conferencia/                     alinhamento e hashes de pixels
  relatorios/<UTC>/relatorio.pdf
  <configuracao>__<UTC>/
    configuracao.json, execucao.json, avaliacao.json
    deteccoes.csv, anotacoes.csv, por_quadro.csv, pares.csv, pendentes.csv
    resumo.csv, resumo_por_video.csv
    midia/<id>__cfg-<hash>__video-<numero>.mp4
```

Cada MP4 apresenta anotações à esquerda e detecções à direita, a 1280 × 584
pixels e no FPS original. Os vinte MP4s são decodificados novamente pelo
executor para conferir contagem, dimensões e FPS.

O PDF automático mantém **quatro páginas A4 horizontais**, cores, tipografia
e tabelas da seleção, identificando explicitamente a avaliação final:

1. F1, precisão e recall de indivíduos, ordenados pelo F1 exato.
2. Cobertura por classe, falsas detecções, perdas e classificação.
3. Resultados separados por vídeo, com escala de cor fixa.
4. Tempos, configurações e limitações metodológicas.

A [prévia sintética](relatorios/preparacao_final_watershed_20261003/previa_sintetica.pdf)
serve apenas para conferir o layout. Todas as páginas estão marcadas como
**dados fictícios**; seus números não representam resultados do experimento.

Cada execução cria outro batch, preservando os anteriores. Falha apenas no
PDF não desfaz os vídeos e métricas. Para gerar outro relatório posteriormente:

```powershell
& ".\.venv\Scripts\python.exe" ".\scripts\watershed\executar_videos.py" --somente-relatorio ".\resultados\videos\watershed\final\batch__<UTC>"
```

## Conferências realizadas

- **98 testes passaram**, abrangendo plano final, executor, relatório,
  regressão da seleção, detector Watershed, infraestrutura compartilhada de
  vídeo e avaliador de indivíduos.
- Integração final com quatro vídeos artificiais de três quadros: sessenta
  avaliações e vinte MP4s sintéticos, com preservação das entradas.
- Relatório final com **29.550 linhas de métricas artificiais** e quatro
  páginas; a prévia foi renderizada e revisada visualmente.
- `--etapa final --conferir` passou para os quatro MP4s, 5.910 anotações,
  vinte JPEGs e quarenta fontes de procedência reais. Não houve leitura de
  quadros pelo decodificador nem execução de detecção real.
- Plano reproduzido byte a byte. Cinquenta e duas fontes de código serão
  arquivadas; detector, avaliador e demais fontes congeladas foram comparados
  com a seleção anterior. Somente executor de vídeos e relatório têm a
  adaptação de partição permitida explicitamente.
- O leitor atualizado aceitou o batch real de seleção: 67 fontes, vinte
  mídias e 29.250 avaliações, sem reexecutar o detector.
- Revisão independente de código não identificou bloqueadores. A pasta
  `resultados/videos/watershed/final/` não foi criada nesta preparação.

SHA256 do plano final:
`23898fec89b23980134606c2e090640ef3cc4fe4d23e220af3a439d1f2e7aa2b`.

SHA256 do gerador:
`48246286e86b372f8708e287057111385cd0dec262ba9d275e2811928b9e56d3`.

## Arquivos desta preparação

- `scripts/watershed/planejamento_videos_final.py` e `videos/plano_final.json`:
  contrato, procedência e plano final congelado.
- `scripts/watershed/executar_videos.py`: escolha da etapa, plano, saída e
  conferência de integridade do código; núcleo da detecção preservado.
- `analise/relatorio_videos_watershed.py`: leitura e PDF para cada partição.
- `scripts/testes/test_videos_final_watershed.py`, `test_videos_watershed.py`
  e `test_relatorio_videos_watershed.py`: contratos, integração e regressão.
- Este documento, análise dos vídeos de seleção, estado da pesquisa e
  READMEs principal, de análise e de Watershed: comandos e continuidade.

Depois que o pesquisador executar, a próxima ação será conferir os arquivos
e analisar os resultados finais, sem ajustar parâmetros nessa partição.
