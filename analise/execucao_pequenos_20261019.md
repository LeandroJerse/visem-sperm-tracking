# Registro de execução — plano: analise/plano_pequenos_20261019.md

## Continuação autorizada: round1 até round5

Pedido atual autoriza implementar, testar e executar os cinco rounds nas seis
linhas, sem confirmações intermediárias. Não inclui iniciar YOLO nem avaliação
final de vídeos nesta etapa. Aplicadas protocolo-tcc e executing-plans.
Ruling: reutilizar entradas PNG e propostas do round0 com hashes e inventário
conferidos; todas as entradas temporais necessárias já existem nos controles.
Isso evita repetir decodificação, preservando pixels e pesos congelados.
Ruling: manter checkout apenasavaliacao-deteccao já usado, sem commits/limpeza,
para preservar o estado não commitado e os caminhos do pesquisador.
Ruling: área nativa é preservada no clássico; para geometria reduzida usar a
área nativa vezes escala². Caixas adicionais usam área segmentada/circular do
próprio ramo, também multiplicada por escala². Isso mantém unidades nativas,
sem trocar área segmentada por área da caixa.
Memória Graphiti indisponível; decisões registradas neste arquivo.

Implementação rounds1–5 concluída para início dos ensaios: perfis, geometria,
integração opt-in, treino LOGO/aninhado, seleção e relatório de seis páginas.
Revisão independente encontrou cinco falhas de proveniência/desempate;
corrigidas antes de executar: transferência via worker congelado, verificação
dos PNGs mesmo em cache hit, ambiente nas identidades, fontes de métrica/treino
arquivadas, menor k no empate clássico e recusa de modelo selecionado alterado.
O worker aceita somente imagem e caixas novas, sem GT. Round1/2 confrontam
controle k1 com todas as 133 predições congeladas, exigindo igualdade exata.
Revisor não julgou desempenho, convergência, suporte real de folds, duração ou
PDFs: estes itens serão conferidos nas execuções e auditorias desta etapa.

19/10/2026: pesquisador aprovou implementação e testes, começando pelo round0.
Aplicar protocolo-tcc, executing-plans e testes RED/GREEN. Não treinar YOLO.

Ruling: trabalhar no checkout solicitado, branch apenasavaliacao-deteccao,
preservando alterações existentes — artefatos e código recente não estão todos
commitados; novo worktree não conteria o estado científico utilizado. Sem commits,
migrações ou limpeza. Isolar os controles por snapshots com hashes, como no plano.

Ruling: round0 usa pesos completos já congelados do ciclo temporal, tanto k1
quanto entrada selecionada; isso é diagnóstico no desenvolvimento, NÃO OOF.
O novo controle reajustado dos pequenos só existirá no round3. Deduplicar as
linhas cujo vencedor é k1. Nenhum fit é necessário para round0.

Próxima etapa após pequenos: planejar algoritmos modernos, primeiro YOLO.
Decisão do pesquisador: saída única individuo = tipos originais 0 e 2; tipo1
não é alvo. Preservar anotações originais. Definir no futuro plano como tratar
regiões classe1, sem confundir exclusão de alvo com anotação ausente. Não há
pedido de rastreamento de identidades. Treinamento sem limite de tempo imposto;
entregar comando ao pesquisador, que o executará. Não iniciar treino YOLO.
Graphiti indisponível nesta sessão; decisão registrada localmente.

## Implementação e pré-conferência

- Executor, planos, isolamento de fontes históricas e diagnóstico em scripts/pequenos/.
- Gerador dos PDFs em scripts/analise/relatorio_pequenos.py; testes em scripts/testes/.
- 20 testes passaram. Nove condições reais reproduziram exatamente caixas,
  classes e escores no quadro 15:0. Evidência: verificacao_pequenos_controles.json.
  A igualdade foi verificada nessa amostra, não em toda a base.
- Revisão independente identificou namespace packages, vínculo de modelos e
  inventário ao congelamento, ambiente/agregação e auditoria por GT. Corrigidos.
- Round0 concluído: seis linhas, nove condições deduplicadas, 133 alvos cada;
  nenhum treinamento. 1197 avaliações/imagens, seis PDFs, 30 páginas renderizadas
  e conferidas. Auditoria recalculou métricas e verificou originais, anotações,
  identidade dos casos e decodificação das 1197 imagens. Navegação dos filtros
  da galeria não foi verificada no navegador.
- Revisão residual: saída binária não admite avaliação de subtipo 0 versus2.
  Resumo já usava não aplicável; corrigidos os metadados detalhados por quadro
  após execução. Previsões e métricas inalteradas, sem repetir inferência.
  Originais desses JSON preservados em auditoria_pre_correcao/ do batch;
  manifesto correcao_auditoria_binaria.json guarda hashes antes/depois.
  Versões anteriores dos dois scripts em scripts/historico/pequenos_round0/.
- Teste RED observado para semântica binária; após correção, 21 testes passaram.
  Revisão independente encerrada com seus achados tratados.
- Próxima tarefa do plano: propostas espaciais por família, testes sintéticos,
  integração opt-in e round1. Não há novos vídeos neste round0 de imagens.

## Continuação autorizada — rounds1 a5

O pesquisador autorizou executar os cinco rounds nas seis linhas independentes,
sem perguntas intermediárias. Executor: `scripts/pequenos/ciclo.py --through 5`;
log: `tmp/pequenos_round1_5.log`. O índice JSON registra lotes calculados;
auditoria estrutural e inspeção visual são registros separados.

Implementação passou em 39 testes. A revisão independente identificou cinco
problemas de proveniência/cache/desempate, corrigidos antes da execução.
Fontes e planos permanecem congelados durante os lotes. Modelos ficam em
`algoritmos/hibridos/modelos/`; os resultados não contêm código Python.

Primeiros contrastes do round1 (desenvolvimento com filtro congelado, não OOF):
limiarização híbrida passou de F1 0,4613 para 0,5381, mas localizou apenas
1/93 pequenos nessa condição. Blobs clássico piorou com propostas adicionais
(controle 0,4496; candidatos 0,0228–0,0566). Blobs híbrido também piorou
(controle 0,7205; candidatos 0,5040–0,5421), mantendo 0/93 pequenos.
Esses resultados não justificam promoção; os contrastes de geometria e
retreinamento previstos no plano ainda serão avaliados.

As 24 páginas dos primeiros quatro PDFs foram inspecionadas. Evidência por
hash em `verificacao_visual_pequenos_ciclo.json`. Rounds ainda em execução;
não há seleção externa, vídeos novos ou treinamento YOLO nesta etapa.

Diagnóstico posterior, sem mudança do plano ou da métrica: as 93 caixas GT2
têm mediana de largura/altura 19x17 pixels. Nos novos perfis Blobs do round1,
as melhores IoUs por GT2 permaneceram baixas (medianas aproximadamente
0,07–0,14); muitas propostas têm área inferior à anotada. Isso explica por
que diminuir as caixas não corrige esse gargalo. A cobertura não exclusiva
GT2 permaneceu 3 no clássico e 7 no híbrido, apesar do aumento de propostas.
Script reprodutível: `scripts/testes/diagnosticar_geometria_pequenos.py`;
saída: `diagnostico_geometria_pequenos_round1_20261019.json`. Não confundir
essa cobertura com TP exclusivo ou com as detecções após o filtro.

Pendência documental detectada na inspeção do round3 clássico: o gerador
comum herdou a hipótese de reajuste de SVM e a explicação de C/corte para as
linhas clássicas, que têm zero fits. Corrigir a apresentação dos 15 PDFs
clássicos após o executor encerrar, por novo gerador com nome próprio em
scripts/analise/, sem modificar fontes congeladas ou planos usados nos lotes.
Preservar PDFs/renderizações anteriores, regenerar dos mesmos resultados e
reinspecionar. O round3 clássico ainda não deve receber aceite visual.

Resolução: a revisão foi isolada em `scripts/analise/revisoes/`, fora do
inventário congelado dos executores. Igualdade desse inventário conferida
antes/depois; nenhum arquivo-fonte existente foi alterado. O executor de
revisão preserva a documentação em `documentacao_anterior/`, verifica entradas
inalteradas, extrai o texto do PDF para conferir a correção e registra hashes
em `revisao_texto_classico.json`. Assim foi possível revisar lotes já fechados
sem interromper treinos. Os oito primeiros PDFs clássicos revisados tiveram
suas 48 páginas reinspecionadas, incluindo limiarização e Blobs round3.
Aplicar a mesma revisão aos demais lotes clássicos quando terminarem.

Rounds1–4 calculados nas seis linhas. Foram 896 ajustes novos de pipeline
SVM (336 no round3 e 560 no round4), além das avaliações clássicas sem treino.
Verificação pública ampliada: 32 modelos completos, primeiro quadro de cada
um dos nove participantes, total de 288 comparações com o executor. Caixas,
classes e escores coincidiram; isso não é equivalência entre modelo completo
e OOF. Evidência: `verificacao_modelos_pequenos_20261019.json`.

Round4: limiarização híbrida recuperou até 17/93 pequenos com k=7 e peso 2,
mas esse contraste teve F1 0,4936, abaixo de 0,5026/14 pequenos da melhor
condição em F1. Blobs híbrido teve melhor F1 0,6461 versus controle 0,6451,
ambos com 1 pequeno; uma condição temporal sem proposta adicional recuperou 4
com F1 0,6405. Watershed híbrido chegou a 0,5296/2 pequenos versus controle
0,4971/6. Esses são resultados de seleção OOF aparente, não desempenho final.
Blobs clássico com k=9 repetiu 0,4625/3 pequenos, uma configuração temporal
já conhecida; não atribuir esse resultado às novas propostas.

## Fechamento auditado dos rounds1–5

Executor e auditoria final terminaram com exit0. Foram30 lotes nas seis
trilhas,130 condições de saída,17290 imagens comparativas,30 PDFs/180 páginas
inspecionadas e2242 ajustes novos de pipeline SVM (3702 cabeças). Dezoito
condições do round1 excederam o orçamento e foram registradas sem truncamento.
Os15 PDFs clássicos revisados foram reinspecionados; versões anteriores
preservadas. Índice marcado round5_complete_audited, sem próximo round
inventado; seleção externa permanece não iniciada.

39 testes passaram novamente nesta etapa; log tmp/testes_pequenos_finais.log.
A auditoria final verificou originais e entradas congeladas por hashes,
recalculou métricas de todas as previsões, decodificou todas as imagens,
conferiu modelos de folds, pesos e participantes, e vinculou evidência visual
por hash das páginas. Auditoria pública separada:32 modelos,288 comparações.
Interação dos filtros das galerias no navegador não testada.

Conclusão crítica: a melhoria ampla dos pequenos não foi demonstrada. O Blobs
híbrido perdeu F1 no round5; Watershed híbrido ganhou F1, mas perdeu pequenos.
Limiarização híbrida passou de15 para16 pequenos, todos no participante35.
Os controles e resultados negativos permanecem preservados. Não houve
promoção automática, execução em seleção/final, novos vídeos ou treinoYOLO.

Detalhes e contagens: analise_pequenos_round1_5_20261019.md,
sintese_pequenos_round5_20261019.json e auditoria_pequenos_round1_5_20261019.json.
Não modificar os planos históricos congelados ou os fontes de runtime
referenciados pelos modelos para atualizar status de continuidade.
