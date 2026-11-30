# Estado da pesquisa e continuidade

## Comparação justa dos nove sistemas — em execução (25/11/2026)

Plano aprovado integralmente pelo pesquisador em 25/11/2026:
`plano_comparacao_justa_20261125.md` (E1 inventário, E2 protocolo). Validação
cruzada aninhada 5×4 por participante, K=8 candidatos por sistema e dobra,
successive halving igual para as redes, pós-processamento comum (trilhas bruta
e pipeline), rastreamento sobre todos os detectores, custo na mesma máquina.
Autorizado seguir até o final, incluindo a monografia.

- Plano executável congelado: `scripts/comparacao_justa/plano.json`
  (sha `abb0cce8…`). Código em `scripts/comparacao_justa/` e
  `algoritmos/comparacao_justa/`; resultados em `resultados/comparacao_justa/round0/`.
- Clássicos e híbridos concluídos: estágio 1, estágio 2 (`posprocessamento/`),
  teste (`teste/<sistema>/fold*/resumo.json`) e rastreamento (`rastreamento/`).
  F1 de teste agrupado (5 dobras, 20 participantes), bruta | pipeline:
  blobs_hibrido 0,668 | 0,643; limiar_hibrido 0,512 | 0,630; blobs_classico
  0,570 | 0,595; watershed_hibrido 0,498 | 0,541; watershed_classico 0,440 | 0,461;
  limiar_classico 0,401 | 0,429. HOTA (IoU): limiar_hibrido 0,422; blobs_classico
  0,409; blobs_hibrido 0,398 (5118 trocas de identidade); watershed_hibrido 0,354;
  limiar_classico 0,344; watershed_classico 0,338.
- Nota de método: o vídeo 23 não tem anotação nos quadros 823–972 e 1084–1107;
  o rastreamento roda por trecho contínuo anotado (rastreador novo por trecho) e
  combina os trechos como sequências independentes. Único vídeo com lacunas.
- Redes em treino desde 25/11 em três processos independentes da sessão
  (`tmp/comparacao_justa/lancar_<sistema>.cmd`, logs `redes_<sistema>.log`);
  retomam do último checkpoint ao rodar o lançador. Orçamento do plano mantido
  (opção A em 25/11: sem reduzir épocas). Retomadas registradas em `execucao.json`.
- Interrupções de memória (logs preservados em `tmp/comparacao_justa/`): agregação
  com 26 workers (OOM), encerramento pelo ambiente por RAM baixa e `estagio2 test`
  com 28 workers (arquivo de paginação). Com treinos ativos, usar `--workers 4`.
- 27/11/2026 ~13:39: queda de energia. Arquivos gravados segundos antes ficaram
  zerados (rename sem fsync): Faster R-CNN dobra 1 c01 (`execucao.json`,
  `metricas_epocas.json`, `last.pt`, época 13–14) e YOLO11s dobra 1 c07
  (`best.json`, época 6). Ambos movidos para
  `tmp/comparacao_justa/quarentena_queda_20261127/` e retreinados do zero com a
  mesma semente e orçamento (a escolha não dependeu de resultado). YOLO reproduziu
  as épocas 1–3; Faster R-CNN não é determinístico na GPU (época 1: F1 0,6675 vs
  0,6573 antes), logo o c01 da dobra 1 é uma nova realização sob o mesmo protocolo
  — registrar como ameaça menor. Correção: `redes.flush_to_disk` (fsync) antes de
  cada rename; testes 49 OK. Demais arquivos íntegros (JSONs e `gzip -t`).
- 28/11/2026: treino do SSDLite concluído (27/11) e cadeia pós-treino executada
  (`tmp/comparacao_justa/cadeia_rede.cmd ssdlite_mobilenet`, log
  `cadeia_ssdlite_mobilenet.log`, EXIT 0). F1 de teste agregado bruta | pipeline
  0,476 | 0,488; classe 2 localizada 2.813/22.112 (maior entre os sete já
  concluídos); HOTA 0,338, MOTA 0,047. Redação do SSDLite na §5.1 (detecção e
  rastreamento) a partir de síntese provisória de 7 sistemas fora de `monografia/`
  (backup `tmp/backup_monografia_20261128_antes_ssdlite.zip`). Operação: 2 filas
  (YOLO + Faster dobras 0–4; a divisão A/B deixou as épocas 3–4× mais lentas);
  sementes adiadas para depois do Faster (`agendar_sementes.ps1`); cadeia do YOLO
  agendada para o fim do seu treino (`agendar_cadeia_redes.ps1`); custo só com a
  máquina ociosa, após todos os treinos.
- Próximos: estágio 2, teste e rastreamento das redes; custo; consolidação;
  relatório; monografia.
- 26/11/2026: E5 iniciada em paralelo aos treinos (autorizada pelo pesquisador).
  Backup `tmp/backup_monografia_20261126_antes_e5_paralela.zip`. Revistos:
  título (PT/EN), introdução (escopo, pergunta 1, objetivos, método de pesquisa,
  contribuição), método (nova §4.8 "Comparação justa por validação cruzada
  aninhada" com dobras, candidatas, redução sucessiva, dois estágios, trilhas,
  rastreamento, custo e consolidação; incerteza, reprodutibilidade e ameaças),
  tabela e lacuna dos trabalhos relacionados, `GUIA_REDACAO.md`. Referências
  novas conferidas na fonte: Jamieson e Talwalkar (2016), Cawley e Talbot (2010).
  PDF de 83 páginas, sem citação/referência indefinida. Pendentes: resultados,
  conclusão, resumo/abstract, tabelas/figuras da comparação (após E4); `
ev`
  da síntese na introdução e do diagnóstico de 3 seeds.
- 26/11 (noite): resultados reestruturados — nova §5.1 "Comparação principal"
  (detecção, sementes, rastreamento, custo; tabelas via `\IfFileExists`) e
  ciclos de desenvolvimento como §5.2; texto dos seis clássicos/híbridos redigido
  e conferido contra a síntese provisória; `
ev` nas partes das redes, síntese
  crítica, conclusão, resumo e abstract. Gerador
  `scripts/monografia/gerar_tabelas_comparacao_justa.py` (detecção, sensibilidade,
  escolhas, pares, rastreamento, custo, sementes, figura por participante) testado
  com síntese provisória de 6 sistemas fora de `monografia/`. PDF 84 p.
  Custo (`custo.py`) deve rodar com a GPU livre, após os treinos.
- Diagnóstico de sementes (autorizado em 26/11): `scripts/comparacao_justa/sementes.py`
  retreina a candidata escolhida na dobra 1 (teste = painel final) de cada rede
  com sementes 43 e 44 (42 = execução principal), mesmo orçamento de sobrevivente;
  avalia a trilha bruta no teste da dobra 1. Só diagnóstico: não substitui
  escolhas nem entra na consolidação. Smoke e testes ok; fila agendada para
  depois do fim do YOLO11s (`tmp/comparacao_justa/agendar_sementes.ps1`).
- 29/11/2026: para concluir no mesmo dia, sementes de SSDLite/YOLO rodaram em
  paralelo ao Faster principal (concluídas; F1 bruta teste dobra 1: YOLO 0,818/0,840,
  SSDLite 0,547/0,635 para 43/44). Corte aprovado pelo pesquisador: Faster R-CNN
  só com semente 43 (44 interrompida na época 23, checkpoint preservado em
  `fold1_semente44/`, não usado). Semente 44 depois retomada e concluída (F1 bruta teste dobra 1 = 0,758; 37 épocas, melhor 17); o diagnóstico tem 3 realizações por rede. Antes da retomada, relatava-se o Faster com 2 realizações
  (42, 43). Agendador da cadeia do YOLO travou (cadeia lançada à mão); ordem final
  em `tmp/comparacao_justa/agendar_final2.ps1`: cadeias YOLO e Faster → custo
  (máquina ociosa) → consolidação.
- 29/11/2026 ~20:56: a pedido do pesquisador, a semente 44 da Faster R-CNN foi
  retomada do checkpoint da época 22 (estado completo, melhor época 17 conferida),
  restaurando o plano original (sementes 43 e 44 nas três redes). Diagnóstico apenas.
- 29/11/2026 ~23h: revisão crítica da monografia. Oráculo do rastreamento calculado
  na comparação principal (`scripts/comparacao_justa/oraculo_rastreamento.py`): caixas
  anotadas no mesmo rastreador, condição escolhida na validação interna de cada dobra,
  20 vídeos de teste: HOTA 0,987 (pior dobra 0,961), AssA 0,975, 468 trocas. Texto
  corrigido: ganho híbrido x clássico é entre sistemas (gerador difere, SVM não isolada);
  sensibilidades medem tamanho e posição (tamanho apoiado pela calibração); pequenos
  16% pipeline / 19% bruta; painéis antigos (dobras 0-1) dão às redes ~+0,09-0,10 de F1
  médio por participante (exposição ou dificuldade, não separáveis); ameaças: validação
  interna pequena e mistura gerador/classificador; intervalos sem correção múltipla.

## Ampliação dos modernos executada (24/11/2026)

Faster R-CNN e SSDLite-MobileNetV3 treinados (uma execução cada), selecionados,
congelados e avaliados no final. Decisão: YOLO11s r1c01 mantido (seleção
0,639 vs 0,591 vs 0,185). Final descritivo: Faster R-CNN 0,850 > YOLO 0,812;
SSDLite 0,205. Faster R-CNN tem o maior F1 macro nos dois painéis. Detalhes,
batches válidos/invalidados e correção do contrato em
`checkpoint_ampliacao_modernos_20261123.md`. Monografia atualizada (77 p.).
Pendências: deck da defesa, aceite do pesquisador, commit. Sem novo round.

## Transição para revisão autoral (23/11/2026)

Base experimental suficiente para iniciar a revisão da escrita no escopo atual;
primeira versão de 69 páginas já existente. Roteiro por capítulo, matriz de
argumentos/evidências e pendências em `prontidao_redacao_20261123.md`.
PDF conferido por SHA-256 contra a revisão de 22/11, sem alteração.
Round1 permanece encerrado, r1c01 mantido; sem novas buscas ou treinamentos.
Pendências acadêmicas: tratamento das fontes Urbano/SVIA, declaração de IA,
confirmação de título e leitura/aceite pelo autor e orientador.

## Estado vigente — round1 encerrado e monografia revisada (22/11/2026)

- Escopo autorizado concluído: retomada, dois treinos, seleção, final,
  auditoria, inspeção visual e incorporação à monografia. Sem novas buscas.
- r1c02: 115 épocas, melhor 65; r1c03: 120 épocas, melhor 70.
  Originais e tentativa interrompida preservados. Não iniciar novo treino.
- Escolha congelada: manter r1c01. F1 seleção 0,6392 / 0,5243 / 0,5919;
  F1 final 0,8120 / 0,7121 / 0,7622 (r1c01/r1c02/r1c03).
  Cobertura final pequena zero nas três condições. Final descritivo.
- Seis painéis novos conferidos, 16 vídeos integralmente decodificados,
  36 pranchas/108 amostras visualmente vistas e oito páginas do PDF revisadas.
  Galeria: 564 imagens/24 vídeos com o controle; teste interativo bloqueado
  pelo ambiente, limitação documentada. Estado técnico: completed_audited.
- Análise: `analise_yolo_round1_20261122.md`. Artefatos em
  `resultados/modernos/yolo_round1/`; relatório e galeria na raiz desse round.
- Monografia: 69 páginas compiladas e inspecionadas, resultados/conclusão/
  resumo/abstract atualizados, sem referências indefinidas. Duas pendências
  explícitas: textos completos de Urbano/SVIA e decisão sobre declaração de IA.
  Leitura e aceite pelo autor/orientador continuam necessários.
  Registro: `revisao_monografia_20261122.md`; backup em
  `tmp/backup_monografia_20261122_round1_fechado.zip`. Sem commit/push.
- 15 testes passaram; revisão independente sem achados substantivos.
- TrackEval: 48 casos congelados conferidos, uma diferença numérica de
  pareamento CLEAR na seleção; final coincidente. Históricos preservados.
- Sem novo rastreamento (controle mantido); CV YOLO não executada.
  Próximo foco: revisão acadêmica da redação, sem ajuste pelo painel final.

## Registro anterior — Etapa A concluída, YOLO round1 em treino (16/11/2026)

Decisões do pesquisador em 16/11/2026: Etapa A autorizada; sensibilidades
IoU ≥ 0,30 e centro ≤ 10 px aprovadas como diagnóstico fixo; treinos da
Etapa B executados até o final sem confirmações intermediárias;
horizonte de 2 a 6 semanas. Registro em `proposta_geometria_yolo_20261116.md`, seção 5.1.

**Decisões posteriores do pesquisador em 16/11/2026 (mesma conversa):**
commit e push autorizados e feitos (`20714dc`, `96435e2` em
`apenasavaliacao-deteccao`); continuar até o TCC estar completo. Escopo final:
**detecção + rastreamento multiobjeto** sobre o melhor detector, avaliado com
os IDs de `labels_ftid` (MOTA/IDF1/HOTA); fluxo óptico e predição ficam como
trabalhos futuros. Redação da monografia começando já, em
`monografia/` com o modelo `bcc.cls`. Validação cruzada do YOLO agrupada pelos
20 participantes (5 treinos) autorizada para depois do round1, como análise
complementar, sem ajustar nada pelos folds. Fora do Git: modelos SVM, `tmp/`,
`scripts/apresentacao-publica/` e pacotes da apresentação acima de 20 MB.

**Monografia: em redação desde 16/11/2026.** Fonte em `monografia/`
(`monografia.tex`, modelo `bcc.cls`, compila com `tectonic -X compile`).
Regras e fatos fixos em `monografia/GUIA_REDACAO.md`. Tabelas de resultados
geradas por `python -m scripts.monografia.gerar_tabelas` a partir dos JSONs;
não editar à mão. Capítulos de introdução, fundamentação, trabalhos
relacionados e método em redação por subagentes; resultados, conclusão e
resumo dependem do round1 e da validação cruzada. Título novo a confirmar com
o orientador. Em 16/11 chegaram os rascunhos de introdução (4 p.), fundamentação
(12 p.), trabalhos relacionados (5,5 p.) e método (15,5 p.); bibliografia de 48
entradas conferida por DOI; documento compila. Rascunhos ainda **não revisados**;
restam 11 marcadores `
ev{}`. **`monografia/` está fora do Git**
por regra local em `.git/info/exclude` (repositório público): sem cópia de
segurança além do disco. Commit local `02fac7f` (rastreamento) ainda sem push.

**Validação cruzada pelos 20 participantes: autorizada, não iniciada.**
Depende da configuração escolhida no round1; exige plano próprio antes.

**Rastreamento multiobjeto: concluído e auditado (16/11/2026).** Rastreamento
por detecção sobre caixas salvas, sem inferência. Seis condições de um fator.
Congelado na seleção: YOLO t06 (dois estágios por confiança), Blobs híbrido t05
(centros). Final: YOLO HOTA 0,5773, MOTA 0,7329, IDF1 0,7701, 270 trocas;
Blobs híbrido HOTA 0,4950; oráculo 0,9922 (associação quase resolvida; o limite
é a detecção). Por centros ≤ 10 px: YOLO HOTA 0,7516, MOTA 0,8452.
[Plano](plano_rastreamento_20261116.md), [análise](analise_rastreamento_20261116.md),
[auditoria](auditoria_rastreamento_20261116.json), índice
`resultados/rastreamento_20261116.json`. 14 testes; 2 PDFs/8 páginas.
Pendente: conferir métricas contra TrackEval (instalação bloqueada), vídeos MP4
das trajetórias, e reaplicar a condição congelada se o round1 mudar o detector.

**Etapa A — calibração de geometria: concluída e auditada.** Caixas salvas,
sem inferência nem treino. Constante de treino 20×20 px; a = 1,0/0,5/0,0.
Congelado nos vídeos de seleção: YOLO a=0,5 (0,6392 → 0,6624), Blobs híbrido
a=0,5 (0,5392 → 0,5807); Limiar e Watershed híbridos mantêm o controle (a
calibração reduz pequenos localizados). Final com escolhas congeladas:
YOLO 0,8120 → 0,8662; Blobs híbrido 0,7820 → 0,8047; Limiar híbrido 0,4531;
Watershed híbrido 0,6078. Classe 2 no final inalterada (YOLO 0/2936).
Hipótese sustentada em parte: constante única ajuda 13/29 e piora 54.
[Análise](analise_geometria_20261116.md), [auditoria](auditoria_geometria_20261116.json),
índice `resultados/geometria_20261116.json`. 3 PDFs/18 páginas inspecionadas,
2.256 imagens, 36 condições recontadas; 14 testes. MP4 calibrados não gerados.

**Etapa B — YOLO round1: em execução.** [Plano](plano_yolo_round1_20261116.md).
r1c02 (mosaic 1,0, scale 0,5) e r1c03 (duas classes) treinam em sequência,
iniciados às 21:25 UTC; logs em `tmp/yolo_round1_r1c0{2,3}_treino.log`; pesos
em `algoritmos/modernos/yolo/modelos/round1/`. Depois: seleção em imagens e
vídeos por condição, decisão do round em
`resultados/modernos/yolo_round1/congelamento_round1.json`, e só então final.
Não iniciar outro treino enquanto este processo estiver ativo.
Um segundo processo aguarda o fim dos dois treinos e executa
`python -m scripts.modernos.yolo.executar_round1 --stage all` (log em
`tmp/yolo_round1_paineis.log`): não disparar outra instância em paralelo.
Ensaio prévio em pasta temporária: a avaliação do round1 com os pesos do
round0 reproduziu confiança 0,20 e TP/FP/FN 836/467/424 das imagens de seleção.
Ao terminar faltará: inspecionar o PDF do round e os vídeos, auditar, escrever
a análise e atualizar este estado.

Pendências anteriores continuam: QA visual da apresentação (`design-qa.md`),
duas ressalvas da auditoria de 28/10 e trabalho desde 23/09 sem commit.

## Histórico — diagnóstico de geometria e proposta (16/11/2026, antes da aprovação)

Pedido do pesquisador: melhorar híbridos e modernos até resultados adequados
para iniciar a escrita. Codex CLI não
estava disponível no PATH e não foi consultado.

**Executado:** somente diagnóstico exploratório de leitura sobre caixas salvas
(YOLO e Blobs híbrido congelados, seleção e final) e `labels/` originais.
Nenhuma inferência, treino, seleção, commit ou alteração de resultados. O
pareamento exploratório reproduziu exatamente os TP registrados.

**Achado:** o erro dominante em IoU ≥ 0,50 é o tamanho da caixa, não a perda do
indivíduo. Centros com mediana ~2 px de distância; 64–72% dos FN do YOLO têm
detecção sobreposta com IoU 0,3–0,5. F1 YOLO final 0,812 → 0,918 em IoU ≥ 0,30;
seleção 0,639 → 0,880. Blobs híbrido 0,782 → 0,886 e 0,539 → 0,805. A classe 2
não é caixa pequena e soma 36 identidades na base (quatro no final, todas no 82).

**Aguardando aprovação:** [proposta do ciclo de geometria e round1 do YOLO](proposta_geometria_yolo_20261116.md).
Etapa A recalibra o tamanho das caixas salvas, sem inferência; Etapa B são dois
treinos YOLO com um fator cada. Numeração/destino dos rounds, métricas de
sensibilidade e executor dos treinos são decisões pendentes do pesquisador.
Scripts exploratórios: `tmp/diagnostico_geometria_20261116/`.

**Ressalva:** o diagnóstico leu seleção e final; ganhos futuros no final são
descritivos. Pendências anteriores continuam: QA visual da apresentação
(`design-qa.md` bloqueado), duas ressalvas da auditoria de 28/10 e o trabalho
desde 23/09 ainda sem commit no repositório principal.

## Atualização — síntese científica e CSVs YOLO (28/10/2026)

Apresentação solicitada em HTML interativo: [abrir](sintese_global_20261028/index.html).
Análise global, evidências e hashes estão na mesma pasta. Revisão textual do
externa recebida após autorização explícita; sugestões conferidas criticamente.
YOLO foi reavaliado das caixas salvas contra as anotações originais nas três
etapas, reproduzindo integralmente TP/FP/FN e F1. Cada lote possui agora
csv_individuos/ com resumo, por_quadro, pares_tp, erros_fp_fn e deteccoes.
Total: 11820 quadros avaliados; nenhuma nova inferência ou treinamento necessário.
F1 micro final YOLO 0,811953; macro 0,707772. Blobs híbrido macro 0,767267.
A inversão micro/macro e o suporte classe2 restrito ao participante82 são explícitos.
Código JavaScript, links e contagens CSV conferidos. Inspeção visual/interação
no navegador pendente: política do navegador bloqueia o protocolo file local.
A apresentação em Spaces iniciada foi substituída pelo HTML a pedido do usuário.


## Estado vigente — YOLO treinado e avaliação concluída (26/10/2026)

Esta seção substitui o estado de preparação abaixo, preservado como histórico.
O pesquisador concluiu o treinamento. A seleção posterior escolheu confiança
0,20 pelo F1 de indivíduos 0/2 agrupados, com pareamento exclusivo e IoU >= 0,50.
Confiança, pesos e NMS permaneceram congelados nos vídeos de seleção e finais.

- F1: imagens de seleção 0,6524; vídeos de seleção 0,6392; vídeos finais 0,8120.
- Melhor controle final: Blobs híbrido, F1 0,7820. Ganho agregado de 2,99 pontos
  percentuais, com IC95% exploratório incluindo zero; não prova superioridade geral.
- Limitação central: 0/2936 ocorrências pequenas localizadas no final. Nos vídeos
  de seleção, Blobs clássico foi superior ao YOLO. Dados historicamente expostos.
- Entregues e auditados: 8 MP4, 248 imagens (60 brutas diagnósticas), 3 PDFs com
  15 páginas revisadas visualmente. Conferidos métricas, controles, hashes,
  congelamento, quadros, mídias e proveniência; 15 testes passaram.
- [Painel com vídeos, imagens e PDFs](../resultados/modernos/yolo/index.html).
- [Análise consolidada](conclusao_yolo_20261026.md) e
  [registro de execução](execucao_yolo_selecao_final_20261026.md).

## Estado vigente — fechamento auditado e YOLO preparado (26/10/2026)

Esta seção substitui as pendências operacionais dos checkpoints históricos
abaixo. Ciclos temporais e de pequenos: implementados, rounds0–5 concluídos;
seleção, congelamento e vídeos finais das seis trilhas agora concluídos.

- Auditoria conjunta terminou com exit0:18 painéis,144 MP4,3864 imagens,
  18 PDFs/108 páginas e211680 frames codificados. Métricas recalculadas,
  hashes/originais/modelos conferidos, mídias reabertas e revisão visual registrada.
- Seis painéis finais:72 MP4. Blobs clássico recuperado em novo lote
  batch__20261026T183500052565Z, com replay certificado para condição idêntica.
  A tentativa parcial anterior permanece preservada; nenhum processo encerrado.
- Nenhum novo ajuste SVM ou escolha por métricas finais. Na seleção somente
  Watershed híbrido promoveu r4c01; as outras cinco trilhas mantiveram frozen.
- F1 final das escolhas congeladas: limiarização clássico0,019524/híbrido0,453091;
  Blobs clássico0,496590/híbrido0,782017; Watershed clássico0,577389/híbrido0,607763.
  Não há demonstração de melhora geral dos pequenos; dados historicamente expostos.
- [Vídeos, imagens e PDFs](../resultados/paineis_pequenos_20261020.html),
  [análise consolidada](analise_paineis_pequenos_20261020.md),
  [auditoria](auditoria_paineis_pequenos_20261020.json).

YOLO preparado, **não treinado**: YOLO11s,0/2→uma classe indivíduo, classe1
não-alvo. Dataset derivado com1312 imagens de treino e444 de validação;
17 posições sem anotação excluídas explicitamente, sem criar rótulos vazios.
Participantes de seleção/final não entram no treino. Originais preservados.
Ambiente .venv-yolo separado, CUDA/RTX4070Ti conferida, uma inferência sintética
passou, leitores nativos conferiram1756 imagens e10 testes passaram.
Pipeline pós-treino implementado e testado sinteticamente: seleção de confiança,
comparações com seis controles, galerias, vídeos e PDF. Sem resultados reais YOLO
até treinamento e avaliação; gráficos internos de mAP não substituem F1 do projeto.

Comando autorizado para o pesquisador executar na raiz:
`& .\scripts\modernos\yolo\treinar.ps1`

[Instruções completas](../algoritmos/modernos/yolo/README.md),
[proveniência da preparação](preparacao_yolo_20261026.json),
[plano e decisões](plano_fechamento_yolo_20261026.md).
Próxima etapa: pesquisador executa treino; depois comparar via selection_images
→ vídeos de seleção → congelamento → vídeos finais. Não ajustar pelo final.

## Checkpoints históricos (não representam o estado vigente)

## Etapa atual — seleção e vídeos em execução (20/10/2026)

Autorizado pelo pesquisador: seleção e vídeos, seis trilhas independentes,
controles históricos, foco na localização 0+2. Plano operacional e evidências:
[execução dos painéis](execucao_paineis_pequenos_20261020.md).
Seis painéis de seleção em imagens e seis painéis de vídeos de seleção
concluídos e auditados:72 MP4,2712 imagens,12 PDFs/72 páginas.
Auditoria: `analise/auditoria_etapa_selecao_pequenos_20261020.json`.
Análise: [seleção](analise_selecao_pequenos_20261020.md).
Somente Watershed híbrido supera os dois controles em F1 pontual
(0,3411→0,3431); intervalo inclui zero e pequenos caem44→42.
Ainda não foram executados os vídeos finais deste ciclo.
Transição de controlador pendente de autorização específica: a revisão
automática bloqueou interromper o cálculo duplicado do Blobs. Lote substituto
idêntico já auditado; o controlador antigo continua ativo e não deve disputar
o índice com outro. Pergunta assíncrona enviada ao pesquisador.
Índice navegável: [painéis](../resultados/paineis_pequenos_20261020.html).
48 testes passaram. PDFs revisados a partir das saídas salvas,
sem repetir inferência ou treinamento. O estado abaixo registra o fechamento
anterior dos rounds e deve ser lido como histórico.

## Etapa atual — rounds1–5 concluídos e auditados (19/10/2026)

Autorização atual: executar round1 até round5 nas seis trilhas independentes,
sem perguntas, priorizando localização0+2. Os30 lotes terminaram com exit0;
a auditoria final também terminou com exit0. Métricas recalculadas, imagens
decodificadas, hashes e separação de participantes conferidos. Log:
tmp/auditoria_pequenos_final.log.

- Seis trilhas: limiarização, Blobs e Watershed, clássico/híbrido separados.
- 130 condições de saída,17290 imagens,30 PDFs/180 páginas,2242 ajustes de
  pipeline SVM. Dezoito condições do round1 excederam o orçamento de propostas.
- 39 testes passaram;32 modelos completos conferidos em288 casos de inferência.
- Todas as180 páginas atuais foram inspecionadas; revisão documental dos15
  PDFs clássicos preservou versões anteriores e resultados.
- F1 do round5, controle → procedimento: limiarização clássica0,0599→0,2122;
  híbrida0,4017→0,4792; Blobs clássico0,4496→0,4625; híbrido0,6419→0,6302;
  Watershed clássico0,4108→0,4108; híbrido0,4964→0,5280.
- Pequenos:3→10,15→16,3→3,1→1,9→9,6→1, respectivamente, sobre93 ocorrências.
  Não foi demonstrada melhora ampla dos pequenos. Nenhuma promoção automática.
- Round5 é nested LOGO exploratório condicionado à shortlist adaptativa;
  não é teste independente. Originais preservados; seleção/final não avaliados.

[Índice de PDFs e galerias](../resultados/ciclo_pequenos_20261019.html),
[análise consolidada](analise_pequenos_round1_5_20261019.md),
[auditoria](auditoria_pequenos_round1_5_20261019.json),
[registro de execução](execucao_pequenos_20261019.md).

O round0 anterior continua auditado:1197 imagens,6 PDFs/30 páginas, sem novos
fits, diagnóstico com modelos completos congelados (não OOF). O planejamento
original é preservado por hash em [desenho](desenho_pequenos_20261019.md) e
[plano](plano_pequenos_20261019.md); este estado atualiza sua execução sem
reescrever retrospectivamente os documentos usados nos lotes.

Próxima etapa do ciclo: seleção em imagens/vídeos, congelamento e painel final,
ainda não iniciados. Não repetir rounds concluídos nem ajustar pelo final.
YOLO é etapa posterior: planejar uma classe indivíduo0+2, sem alvo tipo1;
fornecer comando de treino para execução pelo pesquisador. Não iniciar treino
YOLO automaticamente.

## Ciclo anterior concluído

## Fechamento atual — 19/10/2026

**Ciclo temporal concluído tecnicamente.** Retomada autorizada pelo pesquisador; nenhum treino ou round repetido.

- Seis linhas independentes: limiarização, Blobs e Watershed, cada uma clássico/híbrido.
- 36 rounds (round0–round5), 60 lotes auditados, 96 MP4 e 35.400 imagens comparativas.
- 1.224 ajustes de pipeline SVM; seleção em imagens e vídeos, congelamento e painel final concluídos.
- 315 páginas dos PDFs de lote conferidas, mais síntese de quatro páginas gerada e inspecionada.
- 59 testes aprovados no checkpoint de implementação; dois testes de relatório reexecutados após a correção da página vazia (subconjunto, não 61 testes únicos).
- 720 casos imagem/vídeo de seleção e 1.650 controles repetidos exatos.
- Métrica principal: localização 0+2 agrupada, IoU >= 0,50, pareamento exclusivo. Originais preservados.
- Galerias verificadas em disco; interação dos filtros no navegador não verificada.

| Pipeline | F1 k=1 | F1 temporal | Escolha congelada |
|---|---:|---:|---|
| Limiarização clássica | 0.019524 | 0.046264 | k1 |
| Limiarização híbrida | 0.427949 | 0.453091 | aligned_median_k7 |
| Blobs clássico | 0.489895 | 0.496590 | aligned_median_k9 |
| Blobs híbrido | 0.766282 | 0.782017 | extreme_k3 |
| Watershed clássico | 0.577389 | 0.597947 | k1 |
| Watershed híbrido | 0.607943 | 0.636261 | k1 |

O Blobs híbrido tem o maior F1 do painel, mas localiza apenas 2/2.936 ocorrências da classe 2. Não considerar resolvida a detecção dos pequenos. Os dados têm exposição histórica; quatro participantes finais não demonstram generalização independente. Escolhas congeladas preservadas, sem ajuste pelo final.

Entregas: [PDF de síntese](conclusao_ciclo_temporal_20261018.pdf), [métricas e hashes](conclusao_ciclo_temporal_20261018.json), [índice de vídeos, PDFs e imagens](../resultados/ciclo_temporal_20261018.html).

Próximo ciclo sugerido, ainda não executado: propostas multiescala e geometria das caixas para pequenos, com contrastes no desenvolvimento e nova seleção prospectiva. Aceite científico permanece com o pesquisador.

## Histórico de checkpoints (preservado)

## Pausa solicitada pelo pesquisador — 19/10/2026

O pesquisador pediu pausa e retomada amanhã. Não iniciar novas ações experimentais até a retomada.

- Executor temporal terminou com código 0: todas as seis linhas, round0–round5, seleção e vídeos finais computados.
- Nenhum treino/round precisa ser repetido. Índice: resultados/ciclo_temporal_20261018.json.
- 59 lotes já estavam auditados. Último lote: resultados/videos/watershed_hibrido_temporal/final/batch__20261019T011037282640Z.
- As cinco páginas do último PDF foram inspecionadas visualmente e estão legíveis; falta registrar o fechamento dessa auditoria e atualizar os registros globais.
- Auditoria de contagens do último lote concluída com código 0: 5.910 quadros por condição e resumo preservado byte a byte. Falta somente registrar a inspeção visual e fechar os registros globais; não repetir a recontagem.
- Watershed híbrido final: k1 F1 0,607943497; NLM k9 0,636260658. K1 permanece congelado pela seleção. Pequenos: 1/2936 e 0/2936, respectivamente.
- Correção de página vazia do gerador promovida somente após o executor terminar. Dois testes de relatório passaram. Registro: analise/correcao_pdfs_round0_temporais.json.
- Novo scripts/analise/consolidar_temporal.py foi escrito, mas AINDA NÃO EXECUTADO. Deve gerar síntese PDF/JSON/MD a partir das saídas salvas, após fechar os 60 lotes.
- Pendências: fechar auditoria final; verificar proveniência/galerias dos 60 lotes; atualizar status do índice; gerar e inspecionar as quatro páginas da síntese; atualizar plano/validação/análise e entregar links de vídeos.
- A síntese ainda não existe. Não anunciar conclusão documental completa.
- F1 principal do ciclo: indivíduos 0+2 agrupados, IoU >=0,50, pareamento exclusivo. Preservar escolhas congeladas e originais.
- Não há autorização para novos ajustes sobre o painel final. A retomada continua o fechamento já autorizado.

## Checkpoint anterior (histórico)

Atualizado em 19/10/2026.

## Ponto de retomada

**18/10/2026 — execução temporal autorizada em andamento.**

- 36 rounds computados: round0 até round5 nas seis linhas independentes.
- 12 painéis de imagens computados, com métricas e anotações reconciliadas e
  PDFs inspecionados.
- 1.224 ajustes de pipeline SVM; auditorias dos modelos concluídas.
- 59 testes aprovados no checkpoint de implementação.
- 35.272 imagens comparativas conferidas quanto a existência e dimensões,
  em 59 galerias. As seis galerias de vídeos também têm PNGs e associação
  às previsões salvas conferidos; interação no navegador não verificada.
- Blobs híbrido: quatro vídeos de seleção concluídos e auditados, oito MP4.
  F1 agrupado: k=1 0,514251; máximo k=3 0,539184. Recall dos pequenos ainda baixo.
- Limiarização clássica: seleção completa/auditada, oito MP4; k=1 vence
  NLM k=7 (F1 0,257230 contra 0,234478).
- Limiarização híbrida: seleção completa/auditada, oito MP4; F1 0,595166
  para 0,630417 com mediana alinhada k=7; custo de inferência 27,7 vezes maior.
- Watershed clássico: seleção completa/auditada, oito MP4; k=1 vence
  NLM k=9 (F1 0,338306 contra 0,317935).
- Blobs clássico: seleção completa/auditada, oito MP4; F1 0,668702 para
  0,669405 com mediana alinhada k=9, ganho pequeno e incerto; custo 153,4 vezes.
- Watershed híbrido: seleção completa/auditada, oito MP4; k=1 vence NLM k=9
  (F1 0,341069 contra 0,330539). Total: 48 MP4 de seleção concluídos.
- Seis escolhas congeladas antes de todos os seis planos finais;
  hashes e decisões conferidos em `congelamento_temporal_20261018.json`.
  Vídeos finais em execução, incluindo watershed híbrido.
- Blobs híbrido final concluído: oito MP4 e PDF de cinco páginas conferidos.
  F1 k=1 0,766282; máximo k=3 0,782017. Intervalo exploratório do ganho
  [0,006929; 0,018319], bootstrap de quatro participantes; pequenos ainda
  quase não localizados. Não comparar diretamente com F1 de seleção.
- Limiarização clássica final concluída/auditada: oito MP4 e cinco páginas.
  F1 k=1 0,019524; NLM k=7 0,046264. Controle continua selecionado;
  ambos têm desempenho insuficiente, com falhas por participante registradas.
- Limiarização híbrida final concluída/auditada: oito MP4 e cinco páginas.
  F1 k=1 0,427949; mediana alinhada k=7 0,453091. Melhora nos quatro
  participantes; apenas 3 de 2.936 anotações da classe 2 localizadas.
- Watershed clássico final concluído/auditado: oito MP4 e cinco páginas.
  F1 k=1 0,577389; NLM k=9 0,597947. K=1 permanece congelado pela
  seleção; NLM localiza menos pequenos (425 contra 445 de 2.936).
- Blobs clássico final concluído/auditado: oito MP4 e cinco páginas.
  F1 k=1 0,489895; mediana alinhada k=9 0,496590. Custo 117,6 vezes;
  pequenos localizados caem de 30 para 27 entre 2.936 anotações.
- Todos os 720 casos comuns entre imagens e vídeos de seleção têm igualdade exata.
- Seis PDFs do round0 corrigidos com gerador isolado e versionado: quatro
  páginas de conteúdo idênticas; página vazia removida, sem inferência/treino.
  Após o processo ativo, promover a correção do gerador para a fonte principal.

Retomada após interrupção do assistente em 18/10/2026 à noite: o executor
continuou ativo; nenhum treino ou lote foi reiniciado. Limiarização clássica
e os híbridos de limiarização/Blobs finais completos/auditados; apenas Watershed híbrido
final em execução.

Checkpoint de retomada em 19/10/2026: 59 de 60 lotes auditados, 310
páginas de PDF conferidas; só o lote final de Watershed híbrido continua,
no participante 82 (último vídeo). Pasta:
`resultados/videos/watershed_hibrido_temporal/final/batch__20261019T011037282640Z`.
Não repetir rounds, treino ou os cinco lotes finais concluídos.

Executor ativo: `python -m scripts.temporais.painel`, até quatro processos.
Não iniciar outra instância nem modificar as fontes carregadas durante a execução.
Índice canônico: `resultados/ciclo_temporal_20261018.json`.
Documentos: `analise_temporal_round5_20261018.md` e
`metodologia_ciclo_temporal_20261018.md`.

## Checkpoints anteriores desta mesma execução

Os registros abaixo preservam o histórico; não descrevem pendências atuais
quando já superadas pelo ponto de retomada acima.

**18/10/2026 — ciclo temporal completo autorizado e em execução.**
Checkpoint atual:36rounds computados (0–5 nas seis linhas). Treinamento:
252 ajustes no round4 e972 no round5; auditoria de modelos dos três híbridos
concluída. Suite atual59testes aprovados. Painéis históricos/imagens de seleção
e vídeos em execução por `python -m scripts.temporais.painel`, até4processos
e4threads OpenCV por processo, com equivalência de pixels/detecções conferida.

Round5 agrupado: limiarização híbrida0,401698→0,415535; blobs híbrido
0,641857→0,630937; watershed híbrido0,496406→0,489564. Coluna alternativa
do índice mostra perdas também; não há promessa de melhora universal.
33PDFs anteriores regenerados com gráficos por participante, matriz0/2 e
proveniência do gerador; nova conferência visual em andamento. Os seis PDFs
do piloto apresentam página final vazia, a remover no fechamento, sem nova
inferência. Originais, previsões e entradas congeladas não foram alterados.

Checkpoint atual: rounds0–3 concluídos nas seis linhas,24batches e27.984
imagens comparativas; PDFs conferidos integralmente.1.650 controles repetidos
exatos em caixas/classes/escores/anotações. Rounds4–5 iniciados pelo executor
`python -m scripts.temporais.ciclo_treino`; ainda sem conclusão de treino.
Vídeos e painéis externos permanecem posteriores a esta validação.

Checkpoint posterior: seis round2 concluídos e PDFs integralmente conferidos.
Round3 em execução (primeira passagem NLM); rounds4/5 e painéis ainda pendentes.
Análise por participante em `analise_temporal_round2_20261018.md`. O ganho do
Blobs clássico foi consistente (8 melhoras,1 empate); o ganho agregado do
híbrido ocultou perdas em5/9 participantes. Não houve promoção final.
Galerias e PDFs acessíveis pelo índice `resultados/ciclo_temporal_20261018.html`.
Vídeos planejados com até4processos/32CPUs lógicas; isolamento por família
e congelamento anterior ao final preservados.

Atualização posterior: os seis round1 terminaram e seus PDFs foram conferidos.
Round2 iniciado, seguido de round3 no mesmo executor. Atributos k1 dos três
híbridos preparados, sem fit. Diagnóstico das propostas salvas: cobertura
não exclusiva de pequenos (93 anotações) =33 limiarização,7 blobs,9 watershed.
No blobs,65 pequenos não têm sequer centro de proposta dentro da caixa GT;
21 têm centro dentro, mas IoU<0,50. Logo, ajustes só no SVM são insuficientes.
Resultados em `cobertura_propostas_controles_temporais.json` e
`geometria_propostas_controles_temporais.json`; script de análise em
`scripts/analise/diagnostico_propostas_temporais.py`.

O texto a seguir registra checkpoints anteriores da mesma execução.
Seis round0 computados, 18 páginas de PDF inicial inspecionadas e galerias
geradas. Round1 em andamento; índice durável em
`resultados/ciclo_temporal_20261018.json`. Treinamento temporal e painéis
ainda não executados neste registro. Os relatórios ganharam gráficos adicionais
e serão regenerados das predições, sem repetir inferência.

Watershed k=1: 14 comparações sintéticas exatas com controles nativos salvos.
Suite temporal atual: 46 testes aprovados. Implementados treinamento por
participante, seleção aninhada exploratória, cache de imagens com hashes,
painéis separados e exportador MP4 com conferência de decodificação completa.
Revisão independente global em andamento antes dos treinos/painéis reais.

Resultado parcial de desenvolvimento, ainda exploratório: limiarização
clássica k1 F1=0,0598673; média k7 F1=0,0634823 (+12TP, -3FP, -12FN).
Limiarização híbrida congelada mantém k1 como melhor, F1=0,3440654.
Não houve promoção de candidato nem consulta a desempenho dos vídeos finais.

**18/10/2026 — integração temporal do blobs concluída (tarefa4).**
Despacho scripts/temporais/blobs.py; clássico, recovery e binário histórico
mantêm rotas nativas independentes.53 testes aprovados e21 comparações sintéticas
k=1 exatamente iguais aos originais. Limiarização reconferida:14 comparações.
Evidências: analise/verificacao_temporal_blobs.json e validacao_implementacao_temporal.md.
Binário identificado como treinado em classe0, sem alegar retreino para0+2.
Sem treino, rounds ou medição de F1. Próxima unidade: tarefa5, watershed temporal.

**18/10/2026 — integração temporal da limiarização concluída (tarefa3).**
Clássico e híbrido independentes. Adaptadores em algoritmos/classicos/temporal.py
e algoritmos/hibridos/temporal.py; despacho scripts/temporais/limiarizacao.py.
47 testes aprovados;14 comparações sintéticas com clássico s068 e híbrido s017
confirmaram k=1 exatamente equivalente ao nativo. Não houve escolha de novo
campeão, treinamento, round ou medição de F1. Evidências:
analise/verificacao_temporal_limiarizacao.json e validacao_implementacao_temporal.md.
Próxima unidade: tarefa4, integração temporal do blobs e teste de identidade k=1.

**18/10/2026 — leitor temporal e conferência concluídos (tarefa2).**
Scripts em scripts/temporais/; evidências em analise/validacao_implementacao_temporal.md.
31 testes aprovados. Conferidos238 alvos,20 vídeos por metadados/hash e11.760
anotações dos vídeos. Nenhum vizinho superou o alvo esperado na comparação JPEG/MP4.
Saídas: resultados/conferencia_temporal/batch__20261018T144903670203Z/.
Sem treinamento, detecção ou alteração de originais; pixels finais não avaliados.
Próxima unidade: tarefa3, integração temporal da limiarização e equivalência k=1.

**18/10/2026 — núcleo temporal implementado e testado (tarefa1).**
Autorização posterior: execução direta começando pelo núcleo e testes sintéticos.
Código: algoritmos/temporal/agregacao.py. Evidências:
analise/validacao_implementacao_temporal.md. Dez testes sintéticos e13 regressões
do avaliador aprovados. Famílias não alteradas; sem treinamento ou round real.
Próxima unidade: tarefa2, inventário e leitura de janelas dos vídeos.

**18/10/2026 — desenho temporal aprovado e plano de implementação preparado.**
Plano: analise/plano_implementacao_temporal_20261018.md. Autorização desta etapa:
planejamento; implementação, testes novos e experimentos ainda não iniciados.
O pesquisador solicitou comparar o melhor clássico e híbrido de cada família,
separadamente, nos vídeos existentes, variando k e a combinação de frames.
Métrica principal atual para este novo ciclo: F1 de indivíduos 0+2 agrupados;
trocas 0/2 são acertos de localização e erros de classificação. Rótulos intactos.
Desenho: analise/proposta_agregacao_temporal_20261018.md. Nenhum treino ou round
temporal iniciado. A definição dos seis controles exige reavaliação das caixas
dos finalistas de seleção sob a métrica agrupada; não selecionar pelos finais.

**18/10/2026 — watershed híbrido concluído, autorizado nesta conversa.**
Plano: analise/plano_watershed_hibrido_classe0.md. Métrica classe0 estrita.
Reavaliação do round0 concluída sem treino: F1 externo SVM0,616362 e melhor
clássico s0630,582831. Novos rounds1–5 usarão LOGO; não comparar diretamente
OOF antigo (dois folds) com LOGO como se apenas algoritmo tivesse mudado.
Rounds1–5 concluídos: 291 ajustes, melhor F1 interno0,481355, aninhado0,474991,
controle0,441397. Ganho de precisão com perda de recall, não ganho de TP.
Seleção60 imagens concluída; controle0,361254, candidatos0,352008/0,356477.
Vídeos de seleção concluídos: s0000,357360; s0010,346535; s0020,354014.
Controle s000 congelado como campeão, sem promoção dos novos binários.
Quatro vídeos finais concluídos, índice ciclo_classe0.json.
Clássicos finais reavaliados, melhor F1 descritivo s0980,592485.
F1 final híbrido preservado0,613798, contra clássico s0980,592485.
35 testes aprovados; 4.075 imagens,16 MP4s e80 páginas de PDFs conferidas.
Todas as23.460 avaliações híbridas dos vídeos reconstruídas das caixas.
Fontes preservadas. Novos candidatos não promovidos; nenhum ajuste no final.
Entrega: resultados/frame-to-frame/watershed_hibrido/classe0.html.
Conclusão: analise/conclusao_watershed_hibrido_classe0.md.
Metodologia: analise/metodologia_watershed_classe0_20261018.md.
Código anterior e originais preservados; nenhuma revisão Blobs transferida.
Graphiti indisponível; contexto recuperado dos documentos locais.

### Histórico concluído em 06/10/2026

**Execução autorizada em 06/10/2026: reavaliação, novo ciclo Blobs classe0
round0–round5, seleção, vídeos completos de seleção/final e exemplos para TCC.**
Plano: analise/plano_blobs_classe0_rounds_videos.md. Índice novo:
resultados/frame-to-frame/blobs_hibrido/ciclo_classe0.json. Não depende da antiga
condição de avanço para vídeos: a solicitação atual inclui vídeos, mesmo que
documentem limitações. Nenhuma promoção sem evidência.
Reavaliação salva em reavaliacao_classe0/batch__20261006T171308633303Z:
F1 classe0 externo base=0,699470, clássico s082=0,701340. Métrica estrita.
Rounds0–5 concluídos, 283 ajustes reais. Controle OOF F1=0,607730;
melhor configuração OOF=0,658097; seleção aninhada da grade final=0,651464.
O ganho de F1 resulta de menos falsos positivos, com perda de recall.
Modelos completos s000 (controle), s001 (C10) e s002 (C1) salvos com hashes.
Seleção em 60 imagens: F1 controle=0,515539, s001=0,539722, s002=0,541787.
Ciclo inteiro concluído: 12 vídeos de seleção e 8 finais H.264 conferidos.
Campeão s002 congelado antes do final. F1 seleção=0,526636 (controle=0,505038).
F1 final=0,766655 (controle híbrido=0,734824; melhor clássico=0,598938).
Precisão final=0,769388; recall=0,763941, abaixo dos 0,828069 do controle.
Índice visual: analise/apresentacao_tcc_classe0.html. Método detalhado em
analise/metodologia_blobs_classe0_20261006.md. Resumos e vídeos pelo ciclo_classe0.json.
Verificados 29 testes, inferência de modelos carregados, hashes/alinhamento,
decodificação integral dos 20 MP4 e igualdade entre predições salvas e resumos.
Nenhum novo ajuste após congelamento. Vídeos da limiarização são históricos,
com métrica agrupada 0/2. Nenhum vídeo de watershed híbrido encontrado.
Da revisão, 41 negativos seguros aceitos; 22 excluídos por conflito geométrico
com anotações. Inclusão dos revisados não elevou F1 no contraste do round2.

**Regra aprovada em 06/10/2026 e implementada: F1 da classe 0 principal.**
Classes 1 e 2 relatadas separadamente. IoU >= 0,50, pareamento exclusivo e classe
correta. Troca 0/2 não conta como TP0. Base original intacta. Resultados anteriores
abaixo são históricos e podem usar agrupamento 0/2; não comparar diretamente.
Graphiti indisponível na sessão; decisão persistida nos documentos locais.

**Revisão parcial atual aceita para análise, a pedido de Leandro:**
`revisao_5e92dcdd4911.json` em revisao_erros/respostas_recebidas, 151 casos completos
de 11/15/19/60 e 235 pendentes. Não exigir terminar os 386 para analisar.
As 46 respostas anteriores estão preservadas sem alterações. Contagens:
70 indivíduos, 63 artefatos, 5 aglomerados, 13 incertos. Problemas principais:
22 possíveis falhas de anotação, 21 duplicações, 8 caixas inadequadas, 32 adequadas,
68 incertos. Relatório estruturado: revisao_erros/analise_parcial_5e92dcdd4911.json.
Há conflitos com referência: 7 dos 15 pequenos recuperados revisados e 3 dos 5
pequenos perdidos revisados foram marcados como artefato. Conferir esses conflitos
antes de converter respostas em rótulos; não aplicar negativos sobre anotações
positivas automaticamente. Cotas diagnósticas e apenas quatro participantes:
não estimar prevalência global nem afirmar generalização. Nenhum treino ou
alteração de anotação executado. Próxima etapa de treinamento ainda não definida.

Recebido JSON parcial em 06/10/2026: 46 respostas completas, todas do participante
60, e 340 pendentes. Cópia íntegra em revisao_erros/respostas_recebidas/
revisao_898b3b9762c2.json. Interface ganhou botão “Continuar pendentes (todos)”
para sair do último caso de um filtro; teste de regressão passou mantendo as 46
respostas. Mesmo dataset_id e chave de armazenamento local. Backup da interface
e registro correcao_navegacao.json preservados. Nenhum rótulo aplicado ao treino.

**Revisão humana extensa preparada em 06/10/2026; respostas pendentes.**
386 casos / 129 quadros / nove participantes de treino, a partir de OOF base,
RBF HOG e RBF compacto do round5. Interface com contexto, filtros, salvamento
local, exportação/importação JSON. Nenhum treino ou inferência novo.
Página no batch `round5/batch__20261006T133355275814Z/revisao_erros/index.html`.
Resumo e instruções: `analise/revisao_erros_blobs_round5.md`.
Três testes Python e testes JavaScript em memória aprovados; PNGs/hashes/links
conferidos. Inspeção interativa indisponível por bloqueio de URL local no navegador
integrado; três mosaicos inspecionados diretamente. Próximo passo: receber e
analisar `revisao_erros_blobs_round5.json`, sem aplicar respostas automaticamente.

**Ciclo concluído até round5, em 06/10/2026; nenhum avanço para vídeos.**
Round4: batch `batch__20261006T133022079644Z`, 38 ajustes, 1109 imagens,
PDF de quatro páginas conferido. RBF HOG/corte1: F1 0,485573, 25/93 pequenos;
controle: F1 0,601470, 6/93 pequenos. Nenhuma alternativa elegível.
Tentativa anterior preservada: escores divergiam em até 4,44e-16, caixas/classes
iguais; comparação numérica corrigida e sete testes relevantes aprovados.
Round5: batch `batch__20261006T133355275814Z`, 135 ajustes concluídos;
seleção aninhada manteve `r5c01` nos nove participantes. Mesmas métricas da base:
F1 interno/aninhado 0,601470, recall 0,731197, pequenos 6/93. Externo: F1
0,677419, pequenos 0/41; clássico s082: F1 0,679389. Sem superioridade comprovada.
PDF de quatro páginas e 1109 imagens do round5 conferidos. Galeria geral contém
5686 imagens dos rounds0–5. Hashes dos originais preservados. 7980 conferências
de preservação da base no round5; métricas do round4 reproduzidas exatamente.
`advance_to_videos=false`: a melhora interna exigida não ocorreu. Nenhuma nova
seleção em vídeos, congelamento ou avaliação final foi executada neste ciclo.
Conclusão e próxima hipótese delimitada (não executada):
`analise/conclusao_round4_round5_blobs_rbf.md`.
RBF C=1 com atributos compactos/HOG e cortes0/0,5/1, preservando a base.
Round4: LOGO exploratório, até38 ajustes; round5: confirmação aninhada da
grade completa, até135 ajustes.31 testes aprovados.
Plano: `analise/plano_round4_round5_blobs_rbf.md`.
Índices: `round4_rbf.json` e `round5_rbf.json` em resultados/frame-to-frame/blobs_hibrido.
Usuário autoriza seleção/vídeos se houver ganho justificado. Porta definida
no plano: melhora interna, confirmação aninhada e checagem externa sem regressão
em F1/recall/pequenos; não escolher novos parâmetros pelo externo.

### Etapa anterior: round3

**Round3 de preservação da base concluído e conferido em06/10/2026.**
Batch: `round3/batch__20261006T130958326544Z`.90 ajustes,30 testes aprovados.
Preservação melhorou contra recuperação conjunta, mas não contra controle.
Corte1,5:TP2288/FP5431/F1 0,428304/41 pequenos; controle TP2168/FP2076/
F1 0,601470/6 pequenos. Corte6 empata com controle. Nenhuma promoção.
Trocas0/2 contam como TP e erro de classificação; exemplo:24 dos41 pequenos
localizados foram classificados como0. PDF de quatro páginas e1109 imagens
conferidos. Conclusão: `analise/conclusao_round3_blobs_preservacao.md`.
Galeria geral atualizada com round3; limite atual é excesso de falsos positivos.

### Escopo do round3 executado
Sete condições, LOGO aninhado, até90 ajustes reais. Controle e recuperação
conjunta versus preservação da base nos cortes1,5/3/6, sem mineração.
Plano: `analise/plano_round3_blobs_preservacao.md`.
Índice: `resultados/frame-to-frame/blobs_hibrido/round3_preservacao_base.json`.
30 testes aprovados, incluindo troca0/2 como TP e erro de classificação.
PDF e galeria de imagens integrados. Nenhuma promoção ou vídeo autorizado.
Regra0/2 reafirmada pelo pesquisador e registrada em AGENTS; Graphiti não
disponível nesta sessão, portanto decisão registrada localmente.

### Histórico anterior

**Imagens comparativas adicionadas em 06/10/2026, a pedido do pesquisador.**
Galeria: `resultados/frame-to-frame/blobs_hibrido/imagens_ciclo_recuperacao.html`.
2359 PNGs das predições já salvas: round0=538, round1=356, round2=1465.
Mesmo desenho dos clássicos (anotações/detecções lado a lado, cores por classe).
OOF/aninhadas e externo separados; nenhuma inferência ou treinamento repetido.
Todos os PNGs reabertos e comparados aos pixels gerados; originais e anotações
conferidos por hashes e conteúdo. Duas imagens inspecionadas visualmente;
inicialização e troca de configuração da galeria verificadas em teste JavaScript.
Gerador: `scripts/analise/imagens_round_hibrido.py`, integrado aos três executores
do ciclo. Versões antes/depois arquivadas. Protocolo visual registrado em AGENTS.
Auditoria: `analise/verificacao_imagens_blobs_recuperacao.json`.
Os resultados experimentais abaixo permanecem inalterados.

**Round2 de cortes da recuperação concluído e conferido em 06/10/2026.**
Batch: `round2/batch__20261006T124418151252Z`. 180 ajustes reais concluídos.
Controle r2c01 mantido em todos os nove folds e na escolha final. Melhor F1
da recuperação:0,576267 (sem mineração, corte6), abaixo do controle0,601470;
pequenos caíram de75/93 no corte0 para6/93 no corte6. Com mineração, F1 menor
em todos os cortes pareados. Nenhuma promoção. PDF de cinco páginas conferido.
Conclusão: `analise/conclusao_round2_blobs_cortes.md`.
Próxima proposta: diagnóstico por ramo e etapa dos pequenos perdidos e falsos
alarmes, antes de alterar atributos/treino. Ainda não executada.

### Escopo do round2 executado
Nove condições: controle sem recuperação e cortes0/1,5/3/6 sem/com mineração.
LOGO aninhado, até180 ajustes reais, com reutilização entre cortes equivalentes.
26 testes aprovados. Plano: `analise/plano_round2_blobs_cortes.md`.
Índice: `resultados/frame-to-frame/blobs_hibrido/round2_cortes_recuperacao.json`.
Seleção interna somente; painel externo descritivo e PDF obrigatório no fechamento.
Nenhuma promoção, exclusão ou vídeo nesta etapa.

### Etapa anterior: round1

**Round1 de negativos revisados concluído e conferido em 06/10/2026.**
Batch: `round1/batch__20261006T122701922194Z`. Alteração rejeitada: F1 LOGO
0,257629 -> 0,223266; externo 0,299445 -> 0,253850. FP aumentaram e pequenos
caíram de75 para74/93 e de23 para20/41. Nenhum modelo promovido.
16 negativos foram aprendidos no treino (todos abaixo do corte após ajuste),
mas não houve melhora de generalização. Não atribuir a piora à revisão humana.
30 ajustes concluídos; PDF de quatro páginas conferido. Conclusão detalhada:
`analise/conclusao_round1_blobs_negativos.md`.

### Escopo do round1 executado
Contraste fixo r0c03 sem/com mineração dos 16 negativos; dois possíveis indivíduos
excluídos. Plano: `analise/plano_round1_blobs_negativos.md`.
Índice: `resultados/frame-to-frame/blobs_hibrido/round1_negativos_revisados.json`.
24 testes aprovados; até30 ajustes de pipeline. LOGO exploratório sem busca,
comparação externa descritiva e PDF. Sem promoção, vídeos ou exclusão.

### Etapa anterior

**Novo ciclo de recuperação do Blobs: round0 concluído e conferido em 06/10/2026.**
Batch: `round0/batch__20261006T031327884937Z`. Foram executados 184 ajustes.
A seleção interna manteve r0c01: F1 LOGO 0,601470; externo 0,677419.
r0c03 recuperou 75/93 pequenos no LOGO e 23/41 no externo, mas aumentou
fortemente os falsos positivos (12.793 e 2.127), reduzindo F1 para 0,257629
e 0,299445. Portanto, recuperação melhorou; desempenho global não.
PDF de quatro páginas conferido visualmente. Revisão humana: 18 casos pendentes
em `revisao_negativos/index.html` dentro do batch. Sem mineração nesta execução.
Conclusão: `analise/conclusao_round0_blobs_recuperacao.md`.

Atualização da revisão humana em 06/10/2026: recebidas as 18 respostas;
16 negativos confirmados e dois possíveis indivíduos (n011 e n012).
Cópia preservada em `revisao_negativos/revisao_recebida_20261006.json` no batch.
Identificadores, caixas e campos de hashes conferidos contra o lote original.
As duas suspeitas não são negativos nem novas anotações positivas confirmadas.
Nenhum treinamento adicional foi realizado após esta revisão.
Leandro aprovou o método de revisão visual e autorizou novos lotes de revisão
quando necessários, com sua participação. Priorizar lotes pequenos e diversos;
treinamento e novos rounds continuam sujeitos a escopo específico.
Graphiti indisponível nesta sessão; preferência registrada neste documento.

### Escopo executado
O pesquisador escolheu iniciar no round0 com batches separados dos anteriores.
Plano: `analise/plano_round0_blobs_recuperacao.md`; índice exato:
`resultados/frame-to-frame/blobs_hibrido/ciclo_recuperacao_aninhada.json`.
Quatro condições, LOGO aninhado, até180 ajustes mais quatro modelos completos;
comparação nas mesmas45 imagens externas, sem selecionar por elas. Mineração
desativada até revisão explícita dos negativos. Revisão visual até18 casos e
PDF automático fazem parte do fechamento. Nenhuma exclusão/promoção autorizada.

### Preparação anterior preservada

**Correção de recuperação/treino/seleção do Blobs implementada e testada.**
[Conclusão e estado preciso](conclusao_correcao_blobs_recuperacao.md).
20 testes aprovados; 532 conferências de propostas nos 133 quadros de treino.
Base + escuros com margem 6 cobriu 78/93 pequenos (base: 7/93), com positivos
em sete participantes, mas propostas subiram de 6.569 para 26.766. Não é F1
nem recall final. Novo SVM ainda não treinado/avaliado na base real.
Plano atual: `analise/plano_executavel_blobs_recuperacao_revisao2.json`.
Seleção LOGO aninhada/Pareto pronta; negativos difíceis exigem revisão explícita
ainda ausente. Próxima rodada/numeração e execução experimental a definir.
O candidato não substitui modelos atuais e nenhum resultado anterior foi apagado.

### Ciclo de imagens encerrado antes desta correção

**Novo ciclo do blobs escalas/LOGO concluído e conferido até round5; não promovido.**

Plano: [escalas e validação por participante](plano_blobs_escalas_logo.md).
Índice executável: `resultados/frame-to-frame/blobs_hibrido/ciclo_escalas_logo.json`.
Novos batches em round0–round5 preservam todos os antigos. Implementação candidata
em `algoritmos/hibridos/blobs_escalas.py`; módulo antigo intacto.
[Conclusão e limites](conclusao_blobs_escalas_logo.md) e
[comparação com PDFs antigos/novos](../resultados/frame-to-frame/blobs_hibrido/comparacao_escalas_logo.html).
48 condições contando controles/reprodução, seis testes direcionados aprovados,
6.654 avaliações de quadros auditadas mais 1.068 dos controles. Seis PDFs/32 páginas
revisados. Round5 reproduz exatamente caixas/classes de round4 após retreino.
Busca nos 133 quadros/nove participantes com LOGO; 45 externos descritivos.
F1 externo novo 0,677419; round5 antigo 0,668213; clássico s082 0,679389.
Pequenos externos: 0/41. O critério de substituição não foi cumprido; preservar
antigo e candidato. Nenhum vídeo novo neste ciclo. Não há execução pendente
neste escopo; próxima hipótese de recuperação de pequenos depende de novo plano.

### Registro anterior

**Blobs híbrido concluído até vídeos finais, com desempenho insuficiente.**

[Conclusão, metodologia, resultados e arquivos](conclusao_fluxo_blobs_hibrido.md).
[Assistir aos40 vídeos e acessar os sete PDFs](../resultados/videos/blobs_hibrido/assistir.html).
Rounds2–5 e seleção concluídos. s004 escolhido antes do final: F1 seleção vídeos0,712458;
final0,506888, recall0,480878, pequenos3/2.936. Supera s052(escolhido na seleção clássica,
F1 final0,489895), mas perde para o melhor clássico observado no final s103(0,656233).
A melhora de F1 sobre s052 decorre de menos FP; houve perda de TP e de pequenos.
Não foi atingida a meta de superioridade geral no encontro de indivíduos.

40 MP4s integralmente decodificados;58.800 avaliações de vídeo auditadas;1.800 avaliações
nas imagens de seleção;2.394 OOF e180 externas nos rounds2–5. Sete PDFs/27 páginas revisados.
Galeria com links conferidos; arquitetura preservada. Nenhum retreino/ajuste nos finais.
Não há tarefa de execução pendente neste escopo. Novos experimentos exigem novo plano
que reconheça a exposição destes dados. Watershed não foi executado nesta continuação.

### Registro anterior preservado

**Reorganização conferida; blobs híbrido round1 executado e validado em 05/10/2026.**

Fontes ativas em `algoritmos/` e `scripts/`; avaliadores e geradores de PDFs
agora em `scripts/analise/`. Nenhum `.py` em `analise/` ou `resultados/`.
[Mapa, preservação de versões e verificações](reorganizacao_codigo_20261005.md).
Foram aprovados 178 testes direcionados e reproduzidas 135 predições antigas;
44 modelos existentes carregaram. A bateria geral não foi concluída.

Blobs: [conclusão do round1](conclusao_round1_blobs_hibrido.md),
[plano](plano_round1_blobs_hibrido.md) e
[auditoria](verificacao_round1_blobs_hibrido.json).
Batch `resultados/frame-to-frame/blobs_hibrido/round1/batch__20261005T215956555596Z`.
Escolha r1c04: margem 4 pixels, demais parâmetros do round0 preservados.
F1 OOF 0,482143 → 0,570547; F1 externo 0,626798 → 0,666667.
TP 414 → 443; FP 274 → 253; FN 219 → 190. Pequenos externos: 0/41.
OOF pequenos: 4/93 → 2/93. Vídeo 47 piorou; não há ganho uniforme.
Melhor clássico salvo no painel: F1 0,679389, ainda superior.
665 avaliações OOF e 45 externas auditadas; PDF de três páginas revisado.

Próxima etapa proposta: round2 de geração de propostas pequenas, testando
área mínima com margem 4 fixa e seleção apenas no treino. Não iniciado.
Watershed permanece no round0. Nenhum vídeo novo de blobs foi executado.

### Registro anterior: fluxo de vídeos da limiarização híbrida

**Fluxo de vídeos da limiarização híbrida concluído e conferido em 05/10/2026.**
Seleção em imagens concluída: 36 configurações nos mesmos 60 JPEGs clássicos;
treino restrito aos 133 quadros de nove participantes. Batch
`resultados/frame-to-frame/limiarizacao_hibrido/selecao/batch__20261005T203812339611Z`.
Cinco modelos promovidos: s017, s016, s004, s012 e s008.

Vídeos de seleção concluídos em
`resultados/videos/limiarizacao_hibrido/selecao/batch__20261005T204316319914Z`:
20 MP4s assistíveis, PDF, CSVs e 29.250 avaliações auditadas a partir das caixas.
S017 liderou com F1 0,599001, recall 0,731695 e pequenos 818/5973.
`congelamento_final.json` registra s017 como referência antes do conjunto final.

Vídeos finais concluídos no batch
`resultados/videos/limiarizacao_hibrido/final/batch__20261005T210821249542Z`.
Vinte MP4s finais e 29.550 avaliações auditadas; total de 40 MP4s, 60.960
avaliações conferidas e três PDFs com onze páginas visualmente revisadas.
As cinco configurações e os modelos permaneceram idênticos à seleção.

S017, escolhido antes do final: F1 final 0,448025, recall 0,475635 e
pequenos 807/2936. S004 teve o maior F1 final (0,628425), contra 0,566796
do melhor clássico registrado, mas é um resultado descritivo: não substitui
retrospectivamente a escolha anterior. A seleção não transferiu a liderança.

[Assistir aos 40 vídeos](../resultados/videos/limiarizacao_hibrido/assistir.html).
[Conclusão, tabelas, metodologia e PDFs](conclusao_fluxo_limiarizacao_hibrida.md).
Próxima decisão: revisão visual e desenho de um novo experimento que trate
geometria e representatividade da seleção; nenhuma nova etapa iniciada.

### Registro anterior: conclusão dos rounds em imagens

**Limiarização híbrida: rounds1–5 executados e conferidos. Blobs e watershed: round0.**

[Conclusão, metodologia, PDFs e modelos](conclusao_rounds_limiarizacao_hibrida.md).
Round5 reproduziu round4: F1 externo 0,646109, TP 440, FP 289, FN 193.
Comparado ao round0, F1 subiu (0,577859), mas TP caiu (475) e recall caiu
(0,7504 para 0,6951). Pequenos: 6/41 externos; 0/93 no treino OOF.
Resultado experimental congelado, não aceitação final nem solução satisfatória
para pequenos. Não houve avaliação inédita ou execução de vídeos finais.

Seleção no treino OOF por participante: margem 2, área mínima 24, Sauvola,
atributos compactos, SVM RBF C=10, corte 1. Round4 não melhorou o controle.
29 condições, 28 testes, 3.857 avaliações OOF reavaliadas e 225 externas;
225 predições reproduzidas e 20 páginas de PDF conferidas. Originais preservados.

[Plano da sequência](plano_rounds_limiarizacao_hibrida.md).
Nenhum round6 iniciado. Próxima decisão: propostas pequenas e aceitação por
escala, com discussão explícita do compromisso F1/recall antes de mudar critérios.
Código/modelos em algoritmos/hibridos; executores em scripts/hibridos;
resultados por família/round/batch. Nenhuma fusão ativa.

O lote hibridos_v2 foi apagado pelo pesquisador. Documentos antigos descrevem
seu estado na época; não representam arquivos atualmente disponíveis.
[Reconstrução do round0 das três famílias](padronizacao_hibridos_round0.md).

### Registro anterior: clássicos em 03/10/2026

**Watershed: avaliação final executada e analisada.**

- Batch `batch__20261003T173630992371Z`: **29.550 avaliações**, vinte MP4s,
  quatro vídeos e cinco configurações congeladas, sem ajuste nesta partição.
- [Análise final](analise_videos_final_watershed.md) e
  [PDF consolidado](relatorios/watershed_videos_final_20261003/analise_videos_final_watershed.pdf):
  s098 tem o maior F1 final (**0,587248**); s063 tem **0,577389** e maior recall.
  Sem o vídeo 14, s063 lidera. Não há declaração de superioridade estatística.
- Conferidos 138 hashes de saídas, 5.975 de origens e todas as tabelas de
  caixas, pares e pendentes, sem divergências. Cardinalidade máxima conferida;
  o desempate pela soma de IoUs não foi recalculado.
- Próxima etapa proposta: consolidar a comparação com limiarização e blobs,
  mediante autorização. Nenhum novo algoritmo ou experimento foi iniciado.

### Histórico: preparação final em 03/10/2026

O registro abaixo descreve a preparação anterior à execução já concluída.

- Preparação final autorizada em 03/10/2026. O
  [plano final](plano_videos_final_watershed.md) mantém s063, s064, s061,
  s062 e s098 nos vídeos 14, 24, 38 e 82: **29.550 avaliações previstas**.
- Próximo comando, a executar pelo pesquisador:
  `.venv/Scripts/python.exe scripts/watershed/executar_videos.py --etapa final`.
  Saídas em `resultados/videos/watershed/final/batch__<UTC>/`, com vinte
  MP4 comparativos e PDF automático de quatro páginas no padrão vigente.
- Passaram 98 testes e a conferência real `--etapa final --conferir`.
  Plano reproduzido byte a byte e quatro páginas da prévia fictícia revisadas.
  Nenhum experimento final real foi executado; alinhamento e decodificação
  integral permanecem para a execução.

### Seleção em vídeos analisada em 03/10/2026

- Batch `batch__20260922T025735666411Z`: 29.250 avaliações e vinte MP4s.
  A [análise dos vídeos](analise_videos_selecao_watershed.md) registra a
  conferência de 117 hashes de saídas e 5.894 de origens, sem divergências,
  e a reconciliação das tabelas de caixas, pares e perdas de todos os quadros.
- Ranking: s063, s064, s061, s062 e s098. s063 lidera com F1 **0,338306**;
  sua cobertura de pequenos é 2,23%. A liderança muda ao retirar os vídeos
  52 ou 54. A análise é descritiva, sem nova busca ou ajuste de parâmetros.
- [PDF de sete páginas](relatorios/watershed_videos_selecao_20261003/analise_videos_selecao_watershed.pdf)
  e [estatísticas](estatisticas_videos_selecao_watershed.json) disponíveis.
- Após essa análise, foi autorizada e concluída a preparação final acima.
  Não é necessário repetir a seleção.

### Histórico: preparação dos vídeos de seleção em 21/09/2026

O registro abaixo descreve a preparação anterior à execução agora analisada.

- Aprovadas **s063, s064, s061, s062 e s098**, mantendo os parâmetros da
  seleção em imagens. [Plano e comandos](plano_videos_watershed.md).
- Próximo comando: `scripts/watershed/executar_videos.py --etapa selecao`.
  Execução pelo pesquisador: 5.850 quadros por configuração, 29.250
  avaliações, vinte MP4s e PDF de quatro páginas. Saída em
  `resultados/videos/watershed/selecao/batch__<UTC>/`.
- Conferidos arquivos reais e metadados: quatro MP4s, 5.850 anotações,
  vinte JPEGs de alinhamento e dezenove fontes da seleção. Código anterior
  e dependências preservados. Nenhum detector executado na base.
- Passaram 90 testes: 18 específicos e 72 regressões; vídeos artificiais,
  equivalência de caixas com imagens, interrupções, métricas e integridade.
  Plano reproduzido byte a byte e quatro páginas do PDF fictício revisadas.
- Alinhamento MAE e identidade de pixels serão verificados na execução.
  Após a revisão dos resultados, preparar os vídeos finais 14, 24, 38 e 82.
  Não há plano final preparado ou resultados reais de vídeo nesta etapa.

### Seleção em imagens concluída

- Batch `batch__20260921T203527246803Z`: 114 configurações × 60 imagens,
  6.840 avaliações e PDF de oito páginas. Conferidos 82.468 hashes de saídas
  (7.285.764.581 bytes), 274 entradas/origens e 42 fontes de código.
- Avaliações, pares, pendentes, candidatos e agregações reconciliados em
  todos os 6.840 casos. Pareamentos recalculados das caixas nas 60 imagens
  de cada uma das seis primeiras: **360 avaliações idênticas**.
  PDF e 7.228 fontes conferidos; oito páginas revisadas visualmente.
- Ranking aprovado para os vídeos: **s063, s064, s061, s062 e s098**. F1 respectivamente
  0,342956; 0,341078; 0,315674; 0,302003; 0,291024. Sem empate na quinta vaga.
  O plano de vídeos registra a aprovação posterior à auditoria original.
- s063: 398 TP, 663 FP, 862 FN; 396/1.200 normais, 2/60 pequenos e 28/45
  aglomerados localizados. As cinco propostas não acertaram a classe de
  nenhum pequeno localizado. A área aceita começa em 120 e classe 2 vai
  até 120, restringindo essa previsão a regiões com exatamente 120 pixels.
- Das 862 perdas de s063, 827 têm candidatos sobrepostos, mas com IoU
  insuficiente. Em 687 desses casos a melhor caixa candidata é menor que
  a anotada. Só seis FN têm candidato rejeitado pelo mínimo com IoU suficiente.
  Trocar apenas classes ou baixar apenas o mínimo não resolve o diagnóstico.
- r5c10 corresponde a s110: F1 0,250587, 22º lugar na seleção.
  A liderança muda ao retirar vídeos 52 ou 54; análise descritiva, sem
  validação cruzada ou novo critério. Todos os quadros têm 640×480 pixels.
- [Análise completa](analise_selecao_watershed.md) e
  [estatísticas](estatisticas_selecao_watershed.json) preservam evidências.
  A preparação dos vídeos completos 13, 29, 52 e 54 foi aprovada e concluída.
  Final nos vídeos 14, 24, 38 e 82 permanece posterior. O JSON de estatísticas
  preserva o estado anterior à aprovação, sem reescrever a evidência histórica.

### Registro da preparação da seleção de watershed

- Preparação aprovada após a análise do round5: **114 configurações distintas
  × 60 imagens = 6.840 avaliações** nos vídeos 13, 29, 52 e 54, quadros
  0, 100, …, 1400. São 20 manuais e 94 Otsu, preservando 136 origens
  históricas, parâmetros e critérios. Não há novos ajustes.
- [Plano e comandos](plano_selecao_watershed.md),
  [JSON congelado](../scripts/watershed/selecao/plano.json) e
  [executor](../scripts/watershed/executar_selecao.py) preparados.
  Esse comando reproduz a seleção já concluída; não precisa ser repetido.
- Conferência real sem detecção passou: 274 entradas de integridade,
  60 imagens válidas e 42 fontes de código a arquivar. Saídas do método
  manual e de Otsu são compatibilizadas sem mudar detector ou avaliador.
- PDF automático de oito páginas: ranking completo, cobertura 0/2/1,
  classificação e F1 por vídeo; prévia fictícia revisada visualmente.
  Empates exatos na quinta vaga são sinalizados, sem promoção automática.
- Passaram **93 testes sintéticos e de regressão**: 79 anteriores e 14
  específicos da seleção, incluindo compatibilidade manual/Otsu, repetição,
  interrupções, integridade, empates, casos indefinidos e recuperação do PDF.
  O plano foi reproduzido byte a byte; 42 fontes e os links locais foram
  conferidos. Nenhuma seleção real foi executada nesta preparação.
  A prévia fictícia foi removida após a revisão. A edição preexistente de
  `scripts/configuracoes/limiarizacao.modelo.json` permaneceu intacta.
- Após o pesquisador executar, conferir arquivos e métricas e revisar
  cinco finalistas em conjunto. Somente depois preparar os vídeos completos
  de seleção; a avaliação final continua sendo uma etapa posterior.

### Análise concluída do round5

- Round5: `batch__20260921T193215730860Z`, 14×178 = 2.492 avaliações.
  Conferidos 34.218 hashes de saídas, 4.636 origens, 38 fontes e 1.068
  controles idênticos ao round4. Tabelas, avaliações, pares e pendentes
  reconciliados; pareamentos dos 178 quadros da líder recalculados das caixas.
  PDF original de cinco páginas e 11.078 fontes conferidos, com inspeção visual.
- Líder r5c10: **F1 0,482362**, ante 0,481308 de r4c16/r5c02.
  São 1.887 TP, 2.339 FP e 1.711 FN: +33 TP e +87 FP.
  Otsu −5, semente 0,50, mínimo 120, fechamento 3 e preservação por área.
  Normais: 1.881/3.464; pequenos: 6/134, antes 10/134, todos previstos como 0.
- Melhora sete vídeos e piora cinco. Ao retirar um vídeo por vez entre
  as 114 configurações distintas, r5c10 lidera quatro vezes, r5c12 quatro,
  r4c16 três e r5c13 uma. É análise de sensibilidade, não validação cruzada.
- [Análise do round5](analise_round5_watershed.md) e
  [estatísticas completas](estatisticas_round5_watershed.json) encerram o
  diagnóstico do desenvolvimento. Dos 1.711 FN da líder, 1.591 apresentam
  IoU insuficiente. Nenhuma configuração do round5 acertou a classe 2
  de um pequeno localizado.
- Os cinco rounds foram encerrados, sem round6. A preparação da seleção
  proposta nesta análise foi aprovada e concluída, conforme o ponto de
  retomada acima. As cinco finalistas ainda não foram escolhidas.

### Registro da preparação do round5

- [Plano aprovado e congelado](plano_round5_watershed.md): 14 configurações,
  seis controles e oito combinações novas, nos mesmos 178 quadros.
  São 2.492 avaliações previstas e 114 configurações distintas nos cinco
  planos, incluindo as oito novas ainda não executadas.
- Combina Otsu −3/−5, semente 0,50 e fechamento 3/5; acrescenta um par de
  área mínima 144. Mantém controles com semente 0,35. Cada um dos 14 contrastes
  altera somente um parâmetro, inclusive as referências da combinação tripla.
- Conferência sem detecção passou: 4.636 origens íntegras, 1.068 casos de
  controle disponíveis e 38 fontes de código a arquivar. Detector, caixas,
  escritor de saídas e critérios preservados.
- Mesmo executor: `scripts/watershed/executar_rodada.py --rodada round5`.
  PDF automático de cinco páginas; a última apresenta os contrastes.
  As cinco páginas da prévia fictícia foram conferidas visualmente.
- Passaram 79 testes sintéticos (67 anteriores e 12 novos), incluindo os
  contrastes da combinação tripla, reprodução, falhas e recuperação do PDF.
  O plano foi reproduzido byte a byte e sua matriz conferida com a proposta.
- Após a execução do pesquisador, conferir controles, integridade, diferenças
  por vídeo e limitações; então preparar a seleção em outras imagens.
  Nenhuma rodada real ou seleção foi executada durante esta preparação.
  O pesquisador executou a rodada depois; a conferência está registrada acima.

### Análise concluída do round4

- Batch `batch__20260921T184319705365Z`: 18×178 = 3.204 avaliações completas.
  Conferidos 42.769 hashes de saídas, 4.635 origens, 35 fontes de código
  e 1.068 controles idênticos ao round3. Tabelas, avaliações, pares e metadados
  reconciliados. Pareamentos dos 178 quadros da líder recalculados das caixas
  salvas e idênticos. PDF de cinco páginas e 11.797 fontes conferidos.
- Líder r4c16: F1 **0,481308**, ante 0,478007 no round3. São 1.854 TP,
  2.252 FP e 1.744 FN: +12 TP e −15 FP. Otsu −5, semente 0,50, área 120,
  fechamento 5 e preservação por área. Pequenos: 10/134, todos previstos como 0.
- Melhora em seis vídeos, piora em cinco e empata em um. Ao retirar um
  vídeo por vez, r4c16 lidera seis vezes, r4c08 quatro, r4c15 uma e r4c18 uma,
  entre as 18 configurações. Distância entre as primeiras: 0,000794.
- Semente 0,50, Otsu −3 e fechamento 3 melhoram seus contrastes nas duas
  políticas. Otsu −7 piora. Área 144 elimina FP com perda de cobertura.
  Das 1.744 perdas individuais da líder, 1.625 têm IoU insuficiente.
- [Análise e proposta](analise_round4_watershed.md) e
  [estatísticas](estatisticas_round4_watershed.json) preservam as evidências.
  A proposta de round5 com 14 configurações (seis controles e oito novas)
  foi aprovada e preparada, conforme o ponto de retomada acima.

### Registro da preparação do round4

- [Plano do round4](plano_round4_watershed.md) aprovado e congelado: 18
  configurações, seis controles e 12 novas, nos mesmos 178 quadros.
  São 3.204 avaliações previstas. Otsu −3/−7, áreas 132/144, semente 0,50
  e fechamento 3×3 são contrastados com −5/área 120/semente 0,35/fechamento 5.
  Cada contraste altera um parâmetro; as duas políticas permanecem em pares.
- Conferência sem detecção passou: 4.635 origens íntegras e 1.068 casos
  de controle disponíveis. O código a arquivar tem 35 fontes.
- Mesmo detector, escritor de saídas, métricas e estrutura de pastas.
  PDF automático de cinco páginas; a última compara os 12 refinamentos.
- Passaram 67 testes sintéticos (56 anteriores e 11 novos). As cinco
  páginas da prévia fictícia do PDF foram conferidas visualmente; as 18
  configurações coincidem com a proposta aprovada. Os quatro planos somam
  106 configurações distintas, incluindo as 12 novas ainda não executadas.
- O pesquisador executou a rodada após essa preparação. A conferência está
  registrada acima; o comando permanece disponível para reprodução.

### Registro da análise do round3

- Batch `batch__20260921T174126692210Z`: 24×178 = 4.272 avaliações completas.
  Conferidos 55.596 hashes de saídas, 4.634 de origens, 32 fontes de código
  e 1.068 controles idênticos ao round2. Todas as avaliações, pares, tabelas
  e metadados reconciliados. Os pareamentos dos 178 quadros da líder foram
  recalculados das caixas salvas e coincidiram. PDF de cinco páginas conferido.
- Líder r3c18: F1 **0,478007**, ante 0,466361 no round2. São 1.842 TP,
  2.267 FP e 1.756 FN: +64 TP e +18 FP. Ajuste Otsu −5, área mínima 120,
  semente 0,35, fechamento 5 e preservação por área.
- Melhora em sete vídeos e piora em cinco; 11 e 22 têm as maiores quedas.
  A líder permanece primeira nas doze retiradas de um vídeo, considerando
  as 24 configurações do round3. Diagnóstico descritivo, não significância.
- Pequenos: 7/134 localizados pela líder, todos previstos como normal.
  Das 1.756 perdas individuais, 1.633 têm candidatos com IoU insuficiente.
  A geometria e a cobertura continuam limitações; mudar somente a classe
  0/2 não recuperaria esses objetos.
- [Análise e proposta](analise_round3_watershed.md) e
  [estatísticas](estatisticas_round3_watershed.json) preservam os resultados.
  A proposta de round4 com 18 configurações (seis controles e 12 novas)
  foi posteriormente aprovada e preparada conforme o registro acima.

### Registro da preparação do round3

- [Plano do round3](plano_round3_watershed.md): 24 configurações, seis controles
  e 18 novas. Áreas 108/132, semente 0,60 e ajustes Otsu -5/+5, em pares
  das duas políticas. Controles de área 120 com sementes 0,35/0,50/0,75.
- Mantidos detector, métricas, 178 quadros e saídas por configuração.
  Conferência sem detecção passou: 4.634 origens íntegras, 1.068 casos
  de referência disponíveis; 32 fontes previstas no arquivo de código.
- PDF automático de cinco páginas, com F1 em seis casas decimais e 18
  contrastes de uma variável contra seus controles. Nenhum experimento
  real do round3 foi executado nesta preparação.
- Passaram 56 testes sintéticos (45 anteriores e 11 novos); as cinco páginas
  da prévia fictícia do PDF foram conferidas visualmente. Conferências de
  entrada e leitura dos resultados históricos do round1 e round2 preservadas.
- O pesquisador executou a rodada após essa preparação. A análise está
  registrada acima; o comando permanece disponível para reprodução.

### Registro da análise do round2

- Batch round2 `batch__20260921T161513364669Z`: 32×178 = 5.696 avaliações.
  Conferidos 71.275 hashes de saídas, 3.209 de origens e 712 controles
  idênticos ao round1. Código: 29 fontes arquivadas iguais às atuais.
  Todas as avaliações e agregações reconciliam; os 178 pareamentos da líder
  foram recalculados das caixas salvas e coincidiram. PDF de cinco páginas
  conferido visualmente, com hashes íntegros.
- Líder r2c10: F1 0,466361; 1.778 TP, 2.249 FP e 1.820 FN.
  Frente a r1c11: menos 1.056 FP e 112 TP; melhora em 11 dos 12 vídeos.
  Otsu sem ajuste, área mínima 120, semente 0,35, fechamento 5 e preservação.
- Refinar área acima de 120 não trouxe ganho agregado com mínimo 144.
  Deslocamentos -20/-10/+10/+20 e fechamentos 3/7 perderam para suas
  referências no agregado. Porém -10 melhora sete vídeos e piora cinco:
  ajustes menores próximos de zero ainda podem ser uma hipótese controlada.
- Primeira e segunda posições diferem só 0,000643; retirar um vídeo muda
  a líder em seis das doze retiradas. Resultado descritivo, sem teste de
  significância ou seleção de finalistas.
- Pequenos: apenas 7/134 localizados pela líder, todos classificados como 0.
  A acurácia condicional de 99,49% não implica boa classificação de pequenos.
  Dos 1.820 FN individuais, 1.650 não têm candidato com IoU suficiente.
- [Análise completa](analise_round2_watershed.md) e
  [estatísticas](estatisticas_round2_watershed.json) registram as evidências.
  A recomendação de refinar o round3 foi posteriormente aprovada e preparada
  conforme o registro acima. Nenhuma configuração nova foi executada na análise.

### Registro do round1 e da preparação do round2

- Batch round1 `batch__20260921T143759308685Z`: 48×178 = 8.544 avaliações.
  Conferidos 94.187 hashes de saídas, 457 origens, 24 controles, 24 arquivos
  de código e quatro páginas do PDF. As tabelas reconciliam com as avaliações;
  os 178 pareamentos da líder foram recalculados a partir das caixas salvas.
- Líder r1c11: F1 0,429887; 1.890 TP, 3.305 FP e 1.708 FN. Comparada com
  r1c03, só o mínimo de área muda de 3 para 72: menos 5.258 FP e 14 TP,
  com melhora de F1 nos 12 vídeos. Pequenos: apenas 6/134 localizados.
- r1c12 fica a 0,000445 de F1 da líder; a vantagem muda sem o vídeo 35.
  Preservar e separar continuam como pares. A máscara é a limitação central:
  1.612 FN não têm candidato com IoU suficiente; caixas pequenas e grandes
  coexistem, portanto não se propõe expansão uniforme nesta rodada.
- [Análise completa](analise_round1_watershed.md) e
  [estatísticas](estatisticas_round1_watershed.json) preservam as evidências.
- [Round2 aprovado e preparado](proposta_round2_watershed.md): 32 configurações, quatro
  controles e 28 novas. Refinar mínimos 96/120/144, sementes, fechamento e
  acrescentar Otsu com deslocamentos −20/−10/+10/+20. São 16 pares de políticas.
  A proposta JSON original permanece intacta; o plano executável está em
  `scripts/watershed/rodadas/round2.json`, congelado com hashes e referências.
  Variante separada `variantes_watershed.py`; deslocamento zero delega ao
  detector histórico. `segmentacao.json` registra limiares e pixels por quadro.
- Conferência sem detecção passou: 178 imagens, 3.209 origens íntegras;
  712 casos de controle disponíveis. PDF automático de cinco páginas.
- Passaram 45 testes sintéticos (28 anteriores e 17 novos); cinco páginas
  da prévia fictícia do PDF conferidas visualmente. Leitura das 8.544 linhas
  e 24 controles do round1 preservada; 29 fontes previstas no arquivo de código.
- O pesquisador executou o round2 após essa preparação; a conferência e os
  resultados estão registrados acima. Não houve experimento real durante
  a preparação ou a análise dos artefatos salvos.

### Registro das etapas anteriores de watershed

- Batch watershed `batch__20260921T135941123246Z`: 48 avaliações, 551 hashes de
  saídas e 16 origens íntegros; PDF de duas páginas conferido. Auditoria dos
  mapas confirmou 2.069 regiões candidatas e 1.659 detecções, com caixas,
  áreas, centroides, TXT normalizado e avaliações consistentes.
- Maior F1 inicial: w04, 0,299639 (83 TP, 304 FP, 84 FN). Nenhum dos sete
  pequenos foi localizado. Preservar aglomerados localizou 4/5. Polaridade
  escura com o Otsu atual selecionou majoritariamente fundo e não teve TP.
- `codigo.zip` foi removido pelo pesquisador durante a conferência e
  restaurado com autorização, com hash idêntico ao original. Demais resultados
  e manifesto preservados.
- [Plano do round1](plano_round1_watershed.md): 48 configurações congeladas
  nos 178 quadros. Composição aprovada: quatro
  referências claras, 36 explorações claras e oito escuras, mantendo pares
  das duas políticas. Seed 42; 24 pares, 8.544 avaliações previstas.
- Executor `scripts/watershed/executar_rodada.py --rodada round1` preparado,
  com controles idênticos ao round0, salvamento de todas as imagens/mapas,
  resumos por configuração/quadro/vídeo, ranking com empates exatos e PDF
  automático de quatro páginas. Recuperação do PDF disponível sem detecção.
- Preparação: 28 testes passaram; 457 origens conferidas; quatro páginas do
  PDF inspecionadas com dados sintéticos. Nenhum detector rodou nos dados
  reais naquela preparação. O round1 foi depois executado pelo pesquisador
  e conferido conforme o ponto de retomada acima. Não é necessário repetir round0.

### Registro da preparação do watershed

- Batch final de blobs: `batch__20260921T034832637647Z`. 29.550 avaliações,
  vinte MP4, 149 hashes de saídas e 5.978 de origens íntegros; PDF de quatro
  páginas conferido. Maior F1 final: s103/DoG, 0,656233, com 75.864 trocas
  normal→pequeno entre 95.453 indivíduos localizados e nenhum pequeno localizado.
- [Conclusão de blobs](conclusao_blobs.md): resultados e comparação descritiva
  com limiarização, preservando limitações e histórico de exposição aos dados.
- [Watershed implementado](plano_watershed.md), com caixas de pixels segmentados,
  sementes por fração da distância máxima de cada componente e duas políticas
  aprovadas: separar ou preservar componentes classificados como aglomerados
  pela área, sem emitir pai e filhos juntos.
- Round0: oito configurações × seis imagens de desenvolvimento, mesmas da
  inspeção de blobs. Testes sintéticos de geometria, métricas, executor e PDF
  passaram; a conferência das 16 origens passou sem rodar o detector real.
- O pesquisador executa `scripts/watershed/executar_inspecao.py`; o
  [guia](../scripts/watershed/README.md) descreve saídas e recuperação do PDF.
  O round1 será preparado após o diagnóstico real. Nenhuma rodada futura foi
  executada ou congelada nesta preparação.

### Histórico de blobs

**Cinco rodadas de blobs concluídas, analisadas e documentadas.**
Ver [análise do round5](analise_round5_blobs.md),
[estatísticas com 41 contrastes](estatisticas_round5_blobs.json) e
[documento completo de desenvolvimento](desenvolvimento_blobs.html).

- Batch final de desenvolvimento: `batch__20260921T001209933359Z`.
  14×178=2.492 avaliações, 17.532 hashes de saídas e 363 origens íntegros.
  Quatro controles reproduziram 712 avaliações; PDF de quatro páginas válido.
- Maior F1: **r5c06, 0,568779**, ante 0,567571 no controle r5c04.
  81 FP a menos, 26 TP a menos; ΔF1 +0,001208 e intervalo exploratório
  [−0,007846; +0,011547]. Sete vídeos melhores e cinco piores.
- DoG mantém r5c10/r4c07/r3c24 como melhor referência: F1 0,544980.
- LoG r5c14: F1 0,442669, ante 0,428430. Mesmos 7.959 candidatos;
  317 classes 1→0, com 149 novos TP normais e 168 FP transferidos para
  indivíduos. 130 ganhos vieram do vídeo 35. Nenhum TP anterior perdido;
  os 14 aglomerados pareados permaneceram, FP desse grupo caíram 470→153.
- Pequenos permanecem limitados: melhores SBD/DoG/LoG localizam 3/0/5 de 134.
- Total das cinco rodadas completas: 136 posições de configuração, 24.208
  avaliações e **119 configurações distintas**: 84 SBD, 22 DoG e 13 LoG.

O documento HTML explica a representação, critérios, hipóteses de cada rodada,
resultados que motivaram a seguinte, gráficos, exemplos reais e catálogo das
119 configurações. A entrega específica solicitada após o round5 está concluída.
O relatório futuro de todo o projeto permanece separado desta síntese de blobs.

**Seleção em imagens concluída e auditada; cinco configurações aprovadas.**
O batch `batch__20260921T011058635016Z` completou 7.140 avaliações, com
51.158 hashes de saídas e 134 de entradas/origens íntegros. PDF de sete páginas
conferido. A [análise da seleção](analise_selecao_blobs.md) fundamentou a aprovação, pelo F1 de
indivíduos: **s052 (0,669617), s082 (0,664032), s084 (0,662461), s103
(0,660178) e s051 (0,635693)**. Não há empate na quinta vaga.
As cinco localizaram 2–7/60 pequenos e 0/45 aglomerados. s103 teve 571
trocas de normal para pequeno; s082/s084 têm os mesmos 840 pares acertados.
Essas limitações acompanham a aprovação conjunta, sem alterar o critério.

O [plano desta etapa](plano_selecao_blobs.md) congela todas as 119 configurações
distintas e os mesmos 60 JPEGs dos vídeos 13, 29, 52 e 54 já previstos no
protocolo: frames 0, 100, …, 1400. São 7.140 avaliações, com F1 de indivíduos
e empates exatos; cobertura e classificação são relatadas separadamente.
O registro anterior de composição pendente foi reconciliado com a seção 4
do plano de blobs e com a autorização para preparar esta comparação.
O comando abaixo reproduz a seleção concluída; não é necessário repeti-la agora.

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_selecao.py"
```

O script gera tabelas, ranking, comparações e PDF. `--conferir` valida entradas
sem detectar; `--somente-relatorio BATCH` gera outro PDF sem repetir o teste.
Preparação conferida: 88 testes passaram; plano e 60 entradas conferidos sem
detecção; PDF sintético de sete páginas renderizado e revisado. Hash do plano:
`b33cdd0b1bb16386230bdf4f55a11bf94b57436ceeabe4c163f4aece885636a4`.
**Vídeos completos de seleção concluídos e auditados.** O batch
`batch__20260921T022547636341Z` completou 29.250 avaliações e vinte MP4s,
com tabelas e PDF. Os 129 hashes de saídas originais e 5.897 de entradas/origens
foram conferidos. A [análise](analise_videos_selecao_blobs.md) registra a mesma
ordem da seleção em imagens: s052 (0,668702), s082 (0,660699), s084 (0,660666),
s103 (0,654109) e s051 (0,636091). Pequenos e aglomerados permanecem limitados.
O comando abaixo apenas reproduz essa etapa; não é necessário repeti-la:

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_videos.py" --etapa selecao
```

O alinhamento foi conferido na execução, antes da detecção. Saídas em
`resultados/videos/blobs/selecao/batch__<execucao>/`, com configurações dentro
do batch. A avaliação final das mesmas cinco nos vídeos 14, 24, 38 e 82
foi executada e conferida. Ver o [plano final](plano_videos_final_blobs.md)
e a [conclusão](conclusao_blobs.md). O comando abaixo serve para reprodução.
São **29.550 avaliações e vinte MP4s**, tabelas e PDF, em
`resultados/videos/blobs/final/`, com as 43 cópias de procedência em `origens/`.
Comando de reprodução:

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_videos.py" --etapa final
```

O alinhamento dos vídeos finais foi conferido antes da primeira detecção.
As configurações, caixas e métricas permanecem congeladas. Não executar o
experimento nem ajustar parâmetros automaticamente.

Na preparação, a conferência `--etapa final --conferir` validou
43 origens, 5.910 anotações, vinte referências e quatro MP4s, sem detecção.
A execução real posterior foi concluída e auditada conforme registrado acima.
Os doze arquivos de algoritmos/métricas permanecem iguais aos arquivados
na seleção. Plano final SHA256:
`6a379cd2557906336ef2558aa472c207fb897f37dbec9101699e22f38ae218b7`.
Passaram 58 testes (14 do plano final, 22 do executor e 22 do relatório).
PDF final sintético de quatro páginas renderizado e conferido; nenhum
resultado ou PDF histórico foi alterado.

A organização foi corrigida: 22 cópias de procedência em `origens/` e sete
arquivos na raiz do batch. O manifesto anterior e o mapeamento ficam em
`origens/historico_organizacao/`; mídias, tabelas e PDF preservam seus hashes.
Passaram 46 testes e a conferência posterior dos 131 hashes atuais e das
62 fontes do PDF histórico. Detalhes na análise dos vídeos vinculada acima.

Preparação conferida: 96 testes passaram, PDF sintético de quatro páginas
revisado e `--conferir` do plano real aprovado, sem criar resultados ou
processar frames reais. Plano SHA256:
`cc36923b5a846023e8ee538ea25a8e1ce09791a7ee5f798310165749b512b8ed`.

## Registro da preparação do round5

**Round5 preparado, aguardando execução pelo pesquisador.**
O [plano e as justificativas](plano_round5_blobs.md) registram 14 configurações
nos mesmos 178 quadros: quatro controles e dez novas, totalizando 119 distintas
nos cinco planos. São 2.492 avaliações previstas. Não executar automaticamente.

- SBD: área mínima 56/64/72 × margem 2/3; controles r4c03 e r4c04.
- DoG: resposta 0,10/0,12/0,14 × margem 5/6; controle r4c07.
- LoG: resposta 0,12/margem 6; controle r4c18 e uma variante com limite
  de aglomerado equivalente a diâmetro 28, ante 24. Mesma geometria e
  regras de avaliação; o efeito da mudança entre grupos será medido.
- Mesmo executor, plano v5 e PDF de quatro páginas, com seis pares de
  margem e um par de classificação. Seed 42, sem sorteio em execução.

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_rodada.py" --rodada round5
```

Acrescentar `--conferir` valida entradas e dependências sem detectar.
Depois da execução: conferir integridade e controles, analisar os resultados
e produzir o documento completo de blobs antes da seleção e dos vídeos.
Nenhum resultado do round5 está disponível durante sua preparação.
Passaram 137 testes distintos, a conferência real com `--conferir` e a
reprodução idêntica do plano em Python 3.13.3. O PDF de quatro páginas foi
revisado com dados sintéticos; os quatro planos anteriores foram preservados.

## Registro do round4 e indicação do último refinamento

**Round4 concluído e analisado.**
Ver [análise do round4](analise_round4_blobs.md) e
[estatísticas com 42 contrastes](estatisticas_round4_blobs.json).

- Batch: `batch__20260920T232838676095Z`; 18×178=3.204 avaliações completas.
  22.535 hashes de saídas e362 origens íntegros,24 arquivos de código,
  cinco planos de origem e PDF de quatro páginas conferidos.
- Cinco controles reproduziram890 avaliações,34.635 detecções e4.450 arquivos.
  Candidatos idênticos nos178 quadros dos nove pares de margem.
- **Maior F1 permanece0,567571**, SBD r4c04, repetindo r3c09. Os melhores
  DoG e LoG também são controles, com0,544980 e0,428430.
- Melhor nova: SBD r4c05, área80/margem2, F1 0,566181. Retira139 FP,
  perde62 TP. ΔF1 contra a referência−0,001391, intervalo exploratório
  [−0,039690;+0,041472], cinco vídeos melhores e sete piores.
- DoG: aumentar resposta além da referência derrubou recall; margem8
  piorou os quatro limiares. No vídeo35, resposta0,12→0,16 reduziu TP189→2.
- Pequenos e classificação continuam limitados. Melhores SBD/DoG/LoG
  localizam3/0/5 pequenos; melhor DoG rotula1.275 normais como pequenos.
  A fronteira indivíduo/aglomerado também bloqueia alguns candidatos válidos
  geometricamente, mas não houve novo pareamento nem correção de classes.

Direção recomendada ao concluir a análise: refinamento local de área/caixa
no SBD, região interna de resposta no DoG e investigação criteriosa de
pequenos e da fronteira entre grupos no LoG. Naquela etapa, a lista ainda
não havia sido escolhida. O plano posterior está no ponto de retomada acima.

Esta etapa registrou análise e estatísticas; não alterou executores, parâmetros,
anotações ou resultados. O documento completo de blobs continua previsto
após round5, antes da seleção em outras imagens e dos vídeos.

## Registro do round3 e da preparação do round4

Round3 concluído e analisado; round4 foi preparado e depois executado.
Ver [análise do round3](analise_round3_blobs.md),
[estatísticas com 56 contrastes](estatisticas_round3_blobs.json) e
[plano do round4](plano_round4_blobs.md).

- Batch round3: `batch__20260920T225209430564Z`; 24×178=4.272 avaliações,
  30.046 hashes de saídas e 361 origens íntegros. PDF de quatro páginas.
- Quatro controles reproduziram 712 avaliações, 17.502 detecções e
  3.560 arquivos. Entradas, dependências e detectores iguais aos do round2.
- Melhor F1: SBD r3c09, **0,567571**, ante 0,556433. Diferença +0,011139,
  intervalo exploratório por vídeo [−0,005867;+0,029797]; oito vídeos melhores,
  quatro piores. Interação área × margem sustenta novo refinamento.
- DoG r3c24: F1 **0,544980**, 2.402 normais e nenhum pequeno localizado.
  Dos normais encontrados, 1.275 foram classificados como pequenos.
  F1 de localização e classificação continuam separados.
- LoG r3c18: F1 **0,428430**, cinco pequenos e 14 aglomerados localizados.
  Com resposta0,08, LoG encontrou17 pequenos; preservar essa faixa no round4.
- As caixas melhoraram de forma verificável: mesmos candidatos brutos nos
  12 pares de margem e nas pontes LoG/DoG de resposta0,05 com o round2.

**Round4:** seis SBD (área48/64/80 × margem2/3, distância6), oito DoG
(resposta0,12/0,16/0,20/0,24 × margem6/8) e quatro LoG
(resposta0,08/0,12 × margem5/6). Cinco controles e 13 novas; 109 distintas
acumuladas. Mesmos 178 quadros e critérios. Sem CLAHE, nova escala ou classificação.

Passaram **110 testes distintos**, a conferência das entradas e a reprodução
idêntica do plano. O PDF foi revisado com dados sintéticos. Round4 não foi
executado durante a preparação; são **3.204 avaliações previstas**.

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_rodada.py" --rodada round4
```

A conferência posterior está na [análise do round4](analise_round4_blobs.md).
O comando acima reproduz essa rodada; não inicia o round5.

## Registro do round2 e da preparação do round3

O round2 foi executado e analisado. O round3 foi então preparado e
posteriormente executado conforme o registro acima. A
[análise completa](analise_round2_blobs.md) e as
[estatísticas reproduzíveis](estatisticas_round2_blobs.json) registram as evidências.

- Batch round2: `batch__20260920T203403161690Z`; 32×178=5.696 avaliações,
  41.489 hashes de saídas e 360 origens íntegros; PDF de quatro páginas.
- Quatro controles reproduziram exatamente as 712 avaliações anteriores e
  18.961 detecções nos campos comuns. Nenhuma mudança de critério.
- Melhor F1: r2c11, 0,556433, ante 0,551828 da referência. Área mínima 48
  retirou 276 FP, mas perdeu 81 TP; melhora pequena e variável por vídeo.
- Distância 6 (r2c14): F1 0,555359, oito vídeos melhores e quatro empatados,
  sem piora; hipótese mais consistente para refinamento.
- Bootstrap pareado por 12 vídeos, 10.000 reamostragens, seed42: ΔF1 área48
  [−0,020448;+0,034656]; distância6 [+0,001480;+0,005889]. Intervalos
  exploratórios, sem prova de generalização ou correção da busca adaptativa.
- CLAHE perdeu nas oito comparações agregadas. Decisão: retirar essa frente
  do round3, preservando código e histórico.
- LoG/DoG: F1 0,086331/0,090275; muitos FP, mas o aumento da resposta
  retirou dezenas de milhares de FP com poucas perdas de TP. Muitos candidatos
  próximos de pequenos têm caixas insuficientes; centros não são novos acertos.
- DoG na grade atual não alcança diâmetro para classe1. Essa limitação está
  explicitada; aumentar sigma será uma investigação separada.

**Round3 aprovado:** 12 combinações SBD (área32/48/64 × distância6/12 × margem3/4)
e 12 LoG/DoG (cada método × resposta0,05/0,08/0,12 × margem4/6).
São quatro repetições, 20 novas e 96 distintas acumuladas, dentro do orçamento.
Ver [desenho completo e preparação](proposta_round3_blobs.md) e
[plano congelado](../scripts/blobs/rodadas/round3.json).
O executor e o PDF aceitam a terceira versão do plano, preservando a leitura
das anteriores. Controles: r3c02→r2c14, r3c03→r2c06, r3c04→r2c01 e
r3c08→r2c11. A quarta página do PDF compara as margens em 12 pares da rodada.
São 4.272 avaliações previstas; nenhuma foi executada durante a preparação.
Passaram 85 testes sintéticos e a conferência real das 178 entradas.
O PDF de quatro páginas foi revisado com dados sintéticos; os planos anteriores
e os resultados existentes foram preservados.

Comando para reproduzir o round3, na raiz do projeto:

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_rodada.py" --rodada round3
```

A conferência posterior está na [análise do round3](analise_round3_blobs.md).

## Registro da preparação anterior

O round1 foi concluído e analisado; o round2 foi preparado e posteriormente
executado conforme o registro acima. O [plano do round1](../scripts/blobs/rodadas/round1.json) contém
48 configurações distintas — 12 controles e 36 exploratórias — nos mesmos
178 quadros, totalizando 8.544 avaliações concluídas no batch
`batch__20260920T193937586038Z`. Os 60.056 hashes de saídas e o PDF de oito
páginas foram conferidos, sem divergências.

A [análise do round1](analise_round1_blobs.md) registra os resultados e a
proposta inicial do round2. Melhor configuração: r1c29,
F1 de indivíduos 0,551828, precisão 0,503554 e recall 0,610339. Localizou
2.194/3.464 normais, 2/134 pequenos e 0/109 aglomerados. Dos 1.402 FN de
indivíduos, 602 não têm centro candidato dentro da anotação e 736 têm
centro do grupo correto sem caixa de IoU suficiente. Ampliar todas as caixas
ou apenas mudar a classe 0/2 não resolve esses dois problemas.

Após aprovação de CLAHE e LoG/DoG, o [round2 definitivo](plano_round2_blobs.md)
foi congelado com **32 configurações**: quatro repetições (r1c29/23/26/43),
12 refinamentos isolados, oito CLAHE pareados e oito sondagens LoG/DoG.
São 28 novas, somando 76 distintas. Mantêm-se os 178 quadros, as métricas e
o orçamento de cinco rounds. LoG/DoG entram depois e têm menor esforço de
busca até aqui; não esconder essa diferença. Round1 não é reiniciado.

O preflight do round2 passou: 5.696 avaliações previstas, sem detectar nem
criar resultados. scikit-image 0.26.0 já estava instalado. Código e integração
foram testados somente com imagens sintéticas. A documentação técnica está
no plano, e os comandos estão no [guia de blobs](../scripts/blobs/README.md).

O PDF também foi reformulado após aprovação: quatro páginas com gráficos
ordenados, cobertura, mapa por vídeo e controles. Uma nova versão do round1
foi gerada em `relatorios/20260920T202745884789Z/relatorio.pdf`, dentro do
batch completo acima. O PDF anterior de oito páginas e as métricas permanecem
preservados; `relatorio.json` aponta para o novo. O formato fica automático
para round2, com as métricas atuais, sem retornar ao macro-F1 histórico.

A tentativa `batch__20260920T192425152218Z` terminou com `falhou` após
11 configurações completas e 87 quadros da 12ª: 2.045/8.544 avaliações.
O erro foi `PermissionError / WinError 5` na substituição de `execucao.json`.
Os 13.761 hashes das 11 configurações completas foram conferidos, sem
ausências ou divergências. As saídas parciais da 12ª não integram esses hashes.
Não houve PDF. O bloqueio pode ser temporário; seu responsável não foi identificado.

O salvamento do executor e do relatório passou a repetir a troca de arquivos
nos erros Windows 5/32/33, com espera limitada; erro persistente é propagado.
Não há retomada automática nem mudança de parâmetros. Reexecutar cria outras
pastas; os resultados anteriores não precisam ser apagados. A tentativa
interrompida permanece no histórico do esforço experimental.
Passaram 33 testes da correção: 7 específicos de arquivos e 26 do executor
e relatório. A rodada não foi executada novamente durante esse ajuste.

As caixas pequenas e os candidatos excedentes são problemas de desempenho
identificados pelo round0. Não são um erro de formato nem motivo para exigir
uma calibração completa antes das rodadas. As hipóteses de melhoria devem
entrar nas configurações da busca formal, com referência original e orçamento.

O plano anterior detalhava revisão, filtros, caixas e classificação como
etapas anteriores ao round1. A continuidade acordada incorpora esses estudos às
rodadas, sem exigir F1 mínimo para começar. Revisões visuais adicionais ficam
limitadas a dúvidas concretas; não é necessário classificar manualmente todos
os candidatos para avançar.

## Objetivo e limites

- Comparar detectores de espermatozoides contra as anotações da VISEM-Tracking.
- Métodos clássicos previstos: limiarização manual/Otsu, blobs e Watershed.
  k-NN fica para a abordagem híbrida; métodos modernos serão tratados depois.
- Primeiro imagens, depois vídeos completos. Nesta fase, vídeo significa
  detecção quadro a quadro; não há associação temporal de indivíduos.
- Preservar posições, medidas, origem, unidades e identificação dos quadros
  para estudos futuros de movimento. Índice de detecção não é identidade.
- Rastreamento, velocidade e predição de comportamento são trabalhos posteriores.

## Decisões vigentes de representação e avaliação

1. Anotações são caixas no formato YOLO, com classes **0 normal, 1 aglomerado
   e 2 pequeno (`small_or_pinhead`)**. Originais não são alterados.
2. Indivíduos 0/2 são pareados juntos; aglomerados 1 são pareados separadamente.
   A localização aceita uma troca 0↔2, registrada como erro de classificação
   somente nos pares válidos. Trocar indivíduo e aglomerado afeta o grupo.
3. IoU ≥ 0,50, correspondência exclusiva um para um. Somar TP, FP e FN antes
   de calcular F1. Priorizar **F1 de indivíduos**, com cobertura por classe,
   resultados por vídeo e erros de classificação apresentados separadamente.
4. Ausência de anotações e previsões significa “sem casos”. Previsões sem
   anotações contam como FP e dão F1 zero.
5. Empates exatos permanecem empates para revisão conjunta; não há atualmente
   peso maior da classe 0, desempate estatístico ou piso de recall aprovado.
6. Centro dentro de caixa é diagnóstico geométrico, não novo acerto ou recall.

O macro-F1 das três classes e o desempate pelo F1 normal pertencem ao protocolo
histórico. A regra atual foi aprovada após observar a primeira seleção da
limiarização; essa mudança está documentada e não deve ser apagada.

## Conjuntos e ciclo comum

| Etapa | Dados | Regra |
|---|---|---|
| Round0 de blobs | Seis quadros de desenvolvimento; duas configurações | Inspeção técnica e hipóteses; concluído |
| Rounds1–5 | 178 JPEGs dos vídeos 11, 12, 15, 19, 21, 22, 23, 30, 35, 36, 47 e 60 | Mesmos quadros para todas as configurações; ajustes somente aqui |
| Seleção em imagens | 60 JPEGs dos vídeos 13, 29, 52 e 54 | Comparar todas as configurações distintas congeladas; revisar cinco finalistas |
| Vídeos de seleção | MP4 completos 13, 29, 52 e 54 | Executar as cinco; mesmos vídeos da seleção em imagens |
| Vídeos finais | MP4 completos 14, 24, 38 e 82 | Mesmas cinco congeladas; avaliação descritiva sem novos ajustes |

JPEGs: quadros 0, 100, …, 1400. No desenvolvimento foram excluídos, de forma
acordada, 900 e 1100 do vídeo 23 por ausência de anotação. Nos vídeos, conferir
a correspondência e a presença das anotações previstas no plano antes de
avaliar. Entrada prevista ausente ou divergente interrompe a execução;
não há exclusão automática. Ausência de arquivo não significa ausência de objetos.

Os vídeos finais e parte do histórico já foram vistos. Manter os conjuntos
permite comparações, mas não cria um teste inédito. Vídeos de seleção também
não são independentes de seus JPEGs. O maior F1 final não escolhe
retroativamente uma configuração nem comprova superioridade estatística.

## O que já foi concluído

**Limiarização:** round0, cinco rodadas (48/32/24/18/14 configurações), seleção
de 122 configurações distintas, reavaliação por indivíduos, cinco finalistas
e vídeos de seleção/finais. Finalistas: s068, s067, s090, s099 e s101.
Maior F1 final de indivíduos: 0,566796, empate de s099/s101; nenhuma das duas
localizou as 2.936 ocorrências de pequenos. Ver
[conclusão e limitações](conclusao_limiarizacao.md). Macro-F1 histórico e F1
de indivíduos atual não formam uma única curva de melhoria.

**Blobs:** [detector](../algoritmos/classicos/blobs.py), contrato de medidas,
exportação YOLO, [executor da inspeção](../scripts/blobs/executar_inspecao.py),
avaliação, comparações, PDF e [diagnóstico dos registros](diagnostico_round0_blobs.md).
A inspeção de duas configurações × seis quadros permanece preservada. O
[executor de rodadas](../scripts/blobs/executar_rodada.py) e o
[adaptador de caixas](../algoritmos/classicos/caixas_blobs.py) foram acrescentados
separadamente para o round1.

- Origem: `resultados/frame-to-frame/blobs/round0/inspecao__20260920T041252237886Z`.
- Diagnóstico: `resultados/frame-to-frame/blobs/round0/diagnostico__20260920T175946938558Z`.
- Quadros: 11/0, 12/200, 19/0, 21/0, 23/0 e 36/1300.
- Referência por configuração: 160 normais, 7 pequenos e 5 aglomerados.
- b01 (claros): 619 detecções; F1 de indivíduos 0,005188.
- b02 (escuros): 2.485 detecções; F1 de indivíduos 0,001516.
- 3.104 caixas conferidas: conversão, recorte e exportação coerentes.
- Entre indivíduos com um único centro, a área mediana prevista/anotada foi
  17,50% em b01 (101 casos) e 9,21% em b02 (55 casos).
- Exemplos visuais e relações geométricas sustentam investigar tamanho,
  candidatos excedentes, multiplicidade e pequenos; não validam uma correção.
- Diagnóstico 12/12 concluído, 36 testes sintéticos específicos aprovados;
  integridade dos arquivos de origem e saídas conferida. As demais suítes não
  foram reexecutadas na entrega do diagnóstico; as regressões posteriores
  do round1 estão registradas abaixo. A ficha humana permanece sem pareceres.

O blob retorna centro e diâmetro estimados. A caixa original usa esse diâmetro
como lado, com arredondamento e recorte. O adaptador oferece escala ou margem,
preservando centro, diâmetro, área circular, classe e ordem dos candidatos.
Área circular estimada, área da
caixa e área interna do filtro são medidas distintas. Não há máscara da
cabeça; medidas que dependem dela ficam ausentes, não são inventadas.

## Histórico da preparação do round1 e continuidade acordada

1. **Encerrar o round0 como inspeção concluída**, preservando suas limitações.
2. **Executor e plano do round1 preparados**, reutilizando o avaliador,
   os 178 quadros e a estrutura de resultados, com tabelas, comparações,
   manifestos, código arquivado e PDF. A opção `--conferir` verifica plano,
   dependências, hashes e imagens antes de qualquer detecção, sem criar resultados.
3. **Caixas aprovadas:** manter a original e acrescentar alternativas de
   **escala do diâmetro** ou **margem fixa**, sem combiná-las inicialmente.
   Cada combinação completa é uma configuração e entra no orçamento.
   Escala e margem estão implementadas em módulo separado. Nenhuma variante
   foi declarada superior nem congelada como escolha final.
4. A nova suíte integrada passou em **66 testes sintéticos**, incluindo
   identidade da caixa original, bordas, medidas brutas, planejamento,
   executor e relatório. Também passaram **113 testes de regressão**, totalizando
   **179 testes**. As oito páginas do PDF sintético foram revisadas. A
   conferência real `--conferir` passou para as 48 configurações e os 178
   quadros, sem detecção nem criação de resultados. Isso verifica a implementação,
   não o desempenho na base. Se necessário um piloto
   real do executor, usar o subconjunto já conhecido do round0, registrar a
   execução e não transformar esse piloto em outra busca de parâmetros.
5. **Executar o round1 amplo:** 12 controles vinculados a b01/b02 e 36
   combinações exploratórias de parâmetros do detector, tamanho da caixa
   e limites de classificação, com hipóteses explícitas e seed 42.
   Não fixar um fator “ideal” usando apenas seis imagens.
6. **Rounds seguintes:** concentrar tentativas em regiões promissoras,
   conservar controles e alguma exploração de alternativas. Rever efeitos
   por vídeo/classe e interações; não seguir exclusivamente uma vencedora.
7. **Após concluir e analisar o round5, produzir um relatório do desenvolvimento
   de blobs**, antes da seleção: implementação e adaptações das caixas,
   decisões de comparação e seus motivos, configurações e hipóteses de cada
   rodada, resultados que orientaram a seguinte, reprodução e limitações.
   Separar decisões tomadas antes dos testes de mudanças motivadas pelos resultados.
8. Encerrar no orçamento combinado, congelar candidatas e seguir seleção e
   vídeos. Ganho por rodada não é garantido; resultado insuficiente também
   deve ser documentado, sem ampliar indefinidamente o método.

**Orçamento aprovado:** até cinco rodadas, **48/32/24/18/14**, total de
136 execuções de configuração nos 178 quadros, incluindo controles repetidos,
com teto de 122 configurações distintas. A adaptação de caixa não multiplica
esse teto por três. Inspeções adicionais ficam registradas no esforço total.
O round1 usa seed 42 na geração do plano. A lista final de configurações,
quadros, hashes e versões é a referência de reprodução; seed sozinha não basta.

O pesquisador confirmou os modos, o orçamento e a implementação do round1
em 20/09/2026. As faixas e as 48 combinações foram justificadas e registradas
no plano. O executor lê essa lista, sem sorteio ou ajuste durante a rodada.
A primeira tentativa real foi interrompida conforme o registro acima; sua
repetição completa e análise estão concluídas. A definição numérica do
round2 agora está definida no plano específico, preparado após essa análise.

Não é necessário melhorar candidatos, caixas e classificação completamente
antes do round1. A condição para começar é ter implementação verificável,
saídas comparáveis, plano explícito e recursos para executar a rodada.
O ajuste de desempenho é justamente o trabalho das rodadas.

### Reprodução do round2 concluído

A [descrição do round2](plano_round2_blobs.md) registra o desenho e os motivos.
O [plano JSON](../scripts/blobs/rodadas/round2.json) é a lista congelada para
execução; não contém resultados. A infraestrutura mantém:

- Regra de caixa separada do parser do detector e dos planos do round0;
  original, escala 1 e margem 0 são equivalentes.
- Um executor de rodadas, com resultados em pastas novas, parâmetros originais
  e efetivos, caixas originais e adaptadas, medidas brutas e código arquivado.
- Relatório por configuração, classe e vídeo, com PDF regenerável a partir
  das tabelas salvas, sem repetir o detector.
- **32 configurações completas**, incluindo todos os métodos, processamentos
  e caixas; nenhum fator adicional multiplica esse total.

Na raiz do projeto, a conferência técnica e a execução são comandos separados:

```powershell
& "C:\Python313\python.exe" ".\scripts\blobs\executar_rodada.py" --rodada round2 --conferir
& "C:\Python313\python.exe" ".\scripts\blobs\executar_rodada.py" --rodada round2
```

A conferência não executa o detector. O segundo comando realiza a rodada;
o pesquisador já o executou. Esses comandos reproduzem o round2; não são
a próxima etapa. Round3 a round5 foram concluídos; a continuidade atual está
no ponto de retomada acima.

Na geração e filtragem, os eixos disponíveis são faixa/passo de limiar,
repetibilidade, distância, área interna e filtros de forma. A caixa acrescenta
modo e tamanho; a classificação mantém limites próprios sobre a área estimada.
As combinações devem explorar efeitos conjuntos, com controles para interpretar
os resultados. Segmentação local, k-NN e novos avaliadores não entram nesta entrega.

## Pesquisa que orienta a proposta

O OpenCV descreve a saída do SimpleBlobDetector como pontos com centro e
tamanho estimados; `KeyPoint.size` representa um diâmetro. A documentação não
define uma caixa biológica. Nossa conversão é uma escolha do método, cujo
desempenho deve ser medido contra a referência mantida.
[SimpleBlobDetector](https://docs.opencv.org/4.13.0/d0/d7a/classcv_1_1SimpleBlobDetector.html),
[KeyPoint](https://docs.opencv.org/4.13.0/d2/d29/classcv_1_1KeyPoint.html).

A busca aleatória é uma referência fundamentada para explorar hiperparâmetros
com orçamento limitado. A aplicação implementada é amostragem reproduzível e
equilibrada entre as famílias no round1, seguida de refinamento documentado;
isso é uma escolha deste estudo, sem garantia de vantagem para blobs.
[Bergstra e Bengio, 2012](https://www.jmlr.org/papers/v13/bergstra12a.html).

O ajuste repetido ao mesmo conjunto pode favorecer escolhas que exploram
particularidades da amostra. Por isso, limitar tentativas e separar ajuste,
seleção e avaliação continua relevante, reconhecendo a exposição anterior.
[Cawley e Talbot, 2010](https://www.jmlr.org/papers/v11/cawley10a.html).

## Arquivos para retomar sem reconstruir a conversa

- [Protocolo vigente e histórico](protocolo_rodadas.md).
- [Diagnóstico e exemplos do round0](diagnostico_round0_blobs.md).
- [Plano geral de blobs](plano_blobs.md) e [hipóteses de melhoria](plano_diagnostico_blobs.md).
- [Guia de comandos de blobs](../scripts/blobs/README.md).
- [Plano congelado da inspeção](../scripts/blobs/inspecao/round0.json).
- [Plano congelado do round1](../scripts/blobs/rodadas/round1.json) e
  [desenho e comandos](plano_round1_blobs.md).
- [Reprodução da limiarização](../README.md) e [análise consolidada](conclusao_limiarizacao.md).

Saídas de imagens: `resultados/frame-to-frame/<algoritmo>/<round>/`.
Configuração e execução identificam cada pasta. Vídeos ficam em
`resultados/videos/<algoritmo>/<etapa>/`. Preservar resultados anteriores,
originais e arquivos arquivados; o pesquisador executa os novos experimentos,
salvo autorização específica em contrário.

Branch atual: `apenasavaliacao-deteccao`. `AGENTS.md` e resultados ficam fora
do Git. Há uma edição preexistente de `scripts/configuracoes/limiarizacao.modelo.json`
que não pertence ao trabalho de blobs e deve ser preservada. Esta etapa
acrescentou as variantes autorizadas, o plano round2 e o novo formato do PDF.
Nenhum experimento real foi executado nesta preparação. Novas etapas e
commits seguem o escopo explicitamente acordado.

Permanece prevista, para outra ocasião, uma apresentação completa do percurso
do projeto em HTML. Esta síntese é um registro de continuidade, não substitui
os resultados, planos congelados e justificativas detalhadas das rodadas.
O relatório de blobs após o round5 é uma entrega específica solicitada pelo
pesquisador; explica o que foi feito e por que cada decisão foi tomada.
O desenvolvimento está documentado em HTML; a seleção e os vídeos foram
posteriormente concluídos, conforme o ponto de retomada e a conclusão acima.
