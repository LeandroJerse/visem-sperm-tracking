# Executores dos três híbridos

Os algoritmos completos ficam em `algoritmos/hibridos/limiarizacao.py`,
`blobs.py` e `watershed.py`. Aqui ficam os executores e diagnósticos.

## Round0 independente e PDF automático

```powershell
.\.venv\Scripts\python.exe -m scripts.hibridos.executar_rodada --algoritmo blobs --conferir
.\.venv\Scripts\python.exe -m scripts.hibridos.executar_rodada --algoritmo blobs --rodada round0
```

Aceita também `limiarizacao` e `watershed`. Uma execução cria novo batch;
não sobrescreve resultados anteriores. Este executor atende somente round0. O plano é salvo antes de treinamento e avaliação.

Para recuperar PDF ausente sem repetir treino/detecção:
`python -m scripts.hibridos.executar_rodada --somente-relatorio <batch>`.
Recusa sobrescrever um PDF existente; preserve a versão anterior antes de
regenerar. Use o Python do ambiente do projeto.

## Inferência independente

`python -m scripts.hibridos.predict --algorithm blobs --model algoritmos/hibridos/modelos/blobs/round0/<batch> --image <imagem> --out <json>`.

[Caminhos exatos, metodologia e PDFs](../../analise/padronizacao_hibridos_round0.md).
O lote `hibridos_v2` foi apagado pelo pesquisador. Não é destino ativo.


## Blobs: round1

Executado e conferido: [conclusão](../../analise/conclusao_round1_blobs_hibrido.md).
`python -m scripts.hibridos.rounds_blobs --conferir` valida entradas sem treinar.
O mesmo comando sem `--conferir` executa uma nova tentativa do round1;
não o use para consultar resultados já existentes.
`--somente-relatorio <batch>` recupera um PDF ausente sem repetir o treinamento.
Próximos rounds precisam de seu próprio plano; este executor termina no round1.

## Limiarização: rounds1–5

`python -m scripts.hibridos.rounds_limiarizacao --conferir` verifica entradas.
`--round N` executa uma rodada; `--todos` executa a sequência 1–5.
`--somente-relatorio <batch>` recupera PDF ausente sem retreinar.
Os comandos usam o Python do ambiente do projeto e criam novas tentativas.
Não os execute apenas para consultar resultados já concluídos.

[Conclusão e PDFs](../../analise/conclusao_rounds_limiarizacao_hibrida.md).
A auditoria reproduz as métricas das caixas salvas:
`python -m scripts.analise.auditar_rounds_limiarizacao`.

## Seleção e vídeos da limiarização híbrida

O fluxo autorizado é seleção em imagens, vídeos de seleção, congelamento e
vídeos finais. O executor é `scripts/hibridos/fluxo_limiarizacao.py`.
`--etapa conferir` verifica as entradas sem executar a detecção;
`--etapa imagens` treina as candidatas somente nos participantes de treino
e compara as configurações nas imagens de seleção. Não repita essa etapa
para consultar resultados existentes.

As etapas `--etapa selecao` e `--etapa final` exigem `--selecao` com o
**caminho absoluto** do batch da seleção em imagens. A etapa final exige
que os vídeos de seleção estejam concluídos. As cinco configurações
permanecem congeladas; vídeos finais não ajustam parâmetros.

Cada batch de vídeos contém `assistir.html`, vinte MP4s H.264 em `midia/`,
predições por quadro, métricas e PDF. A galeria abre vídeos com controles;
anotações aparecem à esquerda e detecções à direita. As saídas preservam
FPS e duração dos originais.

Plano: [fluxo de seleção e vídeos](../../analise/plano_fluxo_videos_limiarizacao_hibrida.md).
[Entrega concluída e auditorias](../../analise/conclusao_fluxo_limiarizacao_hibrida.md).
[Assistir aos 40 MP4s](../../resultados/videos/limiarizacao_hibrido/assistir.html).
Auditoria das caixas salvas: `python -m scripts.analise.auditar_fluxo_hibrido_videos
<caminho-absoluto-do-batch-de-imagens> --stage selecao` (ou `final`).
Tabelas no formato clássico: `python -m scripts.analise.exportar_tabelas_fluxo_hibrido
<batch>`; a exportação recusa sobrescrever tabelas existentes.

## Executores históricos

`experiment.py`, `run_rounds.py` e `freeze_fusion.py` preservam a reprodução
do lote anterior; seu uso exige indicação explícita de histórico. Não são
o fluxo ativo para novos rounds. `diagnose_small.py` e `verify.py` analisam
resultados existentes, sem novos treinamentos.

## Diagnóstico independente das propostas

Execute `python -m scripts.hibridos.avaliar_propostas --algorithm blobs`
com o Python do ambiente do projeto; também aceita `limiarizacao` e
`watershed`. Não treina nem seleciona modelos. Compara os três modos de
recuperação sobre o manifesto de treino e desenvolvimento existente.

Saídas separadas em
`resultados/frame-to-frame/<algoritmo>_hibrido/diagnostico_propostas/`.
O executor recusa sobrescrever uma avaliação existente. Geração dos PDFs:
`python -m scripts.analise.relatorio_propostas_hibridas`. Esta etapa diagnóstica não
cria rounds novos; os nomes `round0`, `round1` etc. continuam reservados às
rodadas de experimentação.

## Filtragem das propostas adicionais

`python -m scripts.hibridos.avaliar_filtragem --algorithm blobs` compara os
perfis predefinidos somente no treino, escolhe a menor quantidade de
propostas sem perder nenhuma anotação individual coberta e então confere
o perfil no painel exploratório. Aceita também limiarização (`limiarizacao`)
e watershed. Não retreina o SVM nem ajusta filtros após essa conferência.

Saídas em `<algoritmo>_hibrido/diagnostico_filtragem/`, sem sobrescrever a
avaliação anterior. Inclui cache das caixas e referências às versões de código
arquivadas em `algoritmos/hibridos/historico/` e `scripts/historico/`.
PDFs: `python -m scripts.analise.relatorio_filtragem_hibrida`.


## Blobs híbrido: rounds e vídeos

Plano autorizado: [fluxo blobs](../../analise/plano_fluxo_blobs_hibrido.md).
Round1 usa `scripts.hibridos.rounds_blobs`. Rounds2–5 usam
`scripts.hibridos.blobs_sequencia --round N` ou `--todos`; `--conferir`
valida partições/origens sem treinar. PDFs automáticos; recuperação somente
com `--somente-relatorio <batch>` quando o PDF ainda não existe.

`scripts.hibridos.fluxo_blobs --etapa conferir` verifica seleção;
`--etapa imagens` treina apenas nos participantes de treino e avalia as60
imagens de seleção; `--etapa selecao --selecao <batch-absoluto>` gera os
vídeos de seleção; `--etapa final --selecao <batch-absoluto>` exige seleção
concluída e congela o ranking antes dos vídeos finais. Cada etapa cria seu
próprio batch e não sobrescreve execução anterior. Todos os vídeos são
MP4 H264 assistíveis na galeria `assistir.html` do batch.

Auditoria: `scripts.analise.auditar_fluxo_blobs_videos <batch-absoluto>
--stage selecao` ou `final`. Exportação CSV no formato clássico:
`scripts.analise.exportar_tabelas_fluxo_hibrido <batch-absoluto>`.
Use `.venv/Scripts/python.exe -m` antes de cada módulo acima.

Fluxo blobs concluído: [análise e auditorias](../../analise/conclusao_fluxo_blobs_hibrido.md) e [galeria de40 vídeos](../../resultados/videos/blobs_hibrido/assistir.html). F1 final0,506888; desempenho insuficiente frente ao melhor clássico final. Não executar novos ajustes no conjunto final sem novo plano.
