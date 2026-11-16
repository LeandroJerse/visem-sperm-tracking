# Agregação temporal — plano de implementação

## Entrega do plano — 19/10/2026

| Tarefas | Situação verificada |
|---|---|
| 1 — núcleo | Implementado e testado com sintéticos e controle k=1 |
| 2 — leitor | Índices, janelas, hashes, geometria e anotações conferidos |
| 3–5 — famílias | Seis integrações independentes e equivalência k=1 |
| 6 — métricas/planos | Pareamento 0+2, planos salvos, 60 lotes reconciliados |
| 7 — treino | Folds por participante, scaler dentro do treino, 1.224 ajustes auditados |
| 8 — documentação | PDFs, gráficos, galerias e síntese de quatro páginas inspecionados |
| 9 — vídeos | 48 MP4 de seleção e 48 finais; congelamento anterior aos seis finais |
| 10 — verificação | 59 testes no checkpoint, auditorias e documentação concluídas |

Código em algoritmos/ e scripts em scripts/. Utilitário aprendido em algoritmos/hibridos/individuos_temporal.py; orquestração em scripts/temporais/painel.py. Testes distribuídos pelos módulos de execução/revisão/avaliação. As caixas abaixo preservam o plano inicial; esta matriz não alega execução literal de cada comando originalmente proposto. Interação de filtros no navegador não verificada; aceite científico permanece com o pesquisador.

## Histórico de checkpoints (preservado)

**Autorização atualizada em 18/10/2026:** o pesquisador autorizou executar
todo este ciclo até completar integrações, rounds, validações e comparações,
sem novas perguntas intermediárias. As exigências de autorização futura abaixo
registram o estado inicial do plano e estão atendidas para este ciclo.
Estado efetivo em `estado_pesquisa.md` e no índice
`resultados/ciclo_temporal_20261018.json`; caixas antigas não provam execução.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans para execução direta, ou superpowers:subagent-driven-development se esse método for escolhido pelo pesquisador. Executar tarefa a tarefa; caixas abaixo registram conclusão verificável, não autorização.

**Goal:** Comparar agregação de frames consecutivos com k=1, preservando seis pipelines independentes e priorizando F1 de indivíduos 0+2.

**Architecture:** Um componente temporal puro prepara a imagem; cada família conserva sua geração de propostas, configuração, modelo e inferência. Executores cuidam de vídeos, folds e artefatos; avaliadores e relatórios reutilizam contratos existentes. Não há ensemble entre famílias.

**Tech Stack:** Python do projeto (`.venv/Scripts/python.exe`), NumPy, OpenCV, scikit-learn, unittest e infraestrutura atual de PDFs/galerias. Não instalar dependências sem necessidade demonstrada.

**Spec:** [Desenho aprovado](proposta_agregacao_temporal_20261018.md), aprovado pelo pesquisador em 18/10/2026. Este plano implementa o desenho; ambos devem ser lidos.

## Escopo e restrições globais

- Autorizado agora: preparar este plano. Implementação e execução experimental aguardam autorização da próxima etapa; nenhum commit automático.
- Famílias: limiarizacao, blobs, watershed; variantes classico e hibrido, sempre separadas.
- Classes 0 e 2 agrupadas, IoU >= 0,50, pareamento exclusivo; F1 calculado das somas de TP/FP/FN. Trocas 0/2 são erros de classificação separados.
- k = 1,3,4,5,7,9; NLM apenas 3,5,7,9; frames consecutivos, sem alterar originais.
- Desenvolvimento: 11,15,19,21,22,23,35,36,60; painel histórico: 12,30,47; seleção: 13,29,52,54; final: 14,24,38,82. Conferir manifestos; divergência interrompe a preparação.
- Folds por participante; scaler e amostragem somente no treino. Dados já expostos continuam expostos.
- round0–round5 em linhagem temporal nova; repetição cria batch, não novo número nem sobrescrita.
- Código em algoritmos/; scripts em scripts/; documentos em analise/; resultados sem fontes Python.
- Fotos e vídeos comparativos usam geometria do alvo original. Dados de avaliação nunca são argumentos da inferência.
- Comandos de módulos novos abaixo são contratos A IMPLEMENTAR, não funcionalidades já disponíveis.

## Review Focus

1. MP4 truncado ou índice inexistente: falhar explicitamente, sem trocar pelo último frame (tarefa 2).
2. Vídeo/codec diferente do JPEG exportado: preservar referência MP4 única e detectar desalinhamento geométrico (tarefas 2 e 10).
3. Classe ausente ou nenhum positivo num fold: erro diagnóstico, sem fabricar classe ou usar grupo reservado (tarefa 7).
4. Modelo histórico com hash divergente: recusar carregamento; manter compatibilidade dos módulos públicos (tarefas 3–5).
5. Interrupção durante exportação de vídeo/PDF: preservar predições e marcar documentação pendente, sem refazer treino (tarefas 8–9).

## Mapa de arquivos e contratos novos

Todos os caminhos são relativos à raiz do repositório. Novos módulos são aditivos;
não modificar a lógica dos detectores históricos para facilitar o experimento.

| Arquivos a criar | Responsabilidade |
|---|---|
| algoritmos/temporal/__init__.py, agregacao.py | Validação e combinação de arrays |
| algoritmos/classicos/temporal.py | Adaptador clássico, sem dependência de scripts |
| algoritmos/hibridos/temporal.py | Utilitário temporal de inferência e filtro de indivíduos compartilhado, sem cruzar famílias |
| scripts/temporais/__init__.py, inventario.py, frames.py | Inventário, integridade e decodificação |
| scripts/temporais/limiarizacao.py, blobs.py, watershed.py | Despacho e contratos de cada família |
| scripts/temporais/planos.py, executar.py, treinamento.py, videos.py | Planos, execução, folds e vídeos |
| scripts/analise/avaliacao_temporal.py, relatorio_temporal.py, imagens_temporais.py | Estatística, PDF e galeria |
| scripts/testes/test_temporal_*.py | Testes sintéticos e integrações pequenas |

Reutilizar sem alteração semântica: algoritmos/hibridos/{limiarizacao,blobs,watershed}.py;
algoritmos/hibridos/comum.py::classic_result; features.py::assign/describe;
scripts/analise/avaliacao_individuos.py::avaliar/agregar;
scripts/analise/imagens_round_hibrido.py::comparison e geradores de relatório existentes
como referência visual. Não passar esquema novo diretamente a um gerador sem adaptar.
Se um modelo congelado depender de módulo especializado, usar seu carregador
registrado, não o substituir pelo módulo genérico por causa do nome da família.

Contratos de dados novos (JSON serializável, arrays somente na memória):
- `config`: schema_version, family, variant, k, method, polarity, flow, nlm, reference_id.
- `reference`: ID completo, família, variante, configuração nativa, loader permitido,
  origem do batch, caminhos e SHA256 de modelo, código, caixas e anotações.
- `sample`: ID, participant, split, video_path, video_sha256, frame_index, annotation_path,
  annotation_sha256, width, height, fps e exposure_history.
- `prediction`: sample_id, config_id, boxes (N,4 em x,y,w,h), labels, scores opcionais,
  label_semantics (`native_classes` ou `individual_only`), source_indices e target_index.
- Saída binária usa 0 como código de transporte do grupo, marcada `individual_only`;
  avaliador de grupo pode consumi-la, mas matriz 0/2 e F1 estritos ficam não aplicáveis.
  Nunca chamar esse código de previsão de indivíduo normal nem substituir por GT.

## Tarefa 1 — Núcleo temporal testável

**Arquivos:** algoritmos/temporal/agregacao.py; scripts/testes/test_temporal_agregacao.py.
**Interfaces:** `validate_config(config: dict) -> dict`; `window_indices(target: int, count: int, k: int) -> tuple[int, ...]`;
`aggregate(frames: list[np.ndarray], target_index: int, config: dict) -> tuple[np.ndarray, dict]`.
Arrays BGR uint8 de mesma dimensão; retorno imagem BGR uint8 e diagnóstico sem GT.

- [x] Escrever testes: janela(10,30,4)==(9,10,11,12), janela(0,30,4)==(0,1,2,3), janela(29,30,4)==(26,27,28,29); count<k e k inválido dão ValueError.
- [x] Executar `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_agregacao -v`; observar falha pela ausência da implementação.
- [x] Implementar identidade k=1 com igualdade exata; média float32, mediana com média central para k par, máximo claro/mínimo escuro; clip seguido de np.rint e uint8 uma vez.
- [x] Acrescentar testes: quatro imagens constantes 0,10,20,30 dão média e mediana 15; média de 255 não transborda; nenhuma função modifica o array recebido.
- [x] Implementar Farneback alvo→vizinho e inverso, remap para geometria do alvo, média/mediana com máscara. Valores iniciais técnicos: pyr_scale=.5, levels=3, winsize=15, iterations=3, poly_n=5, poly_sigma=1.2, flags=0; inválido se fora da imagem, erro ida/volta>1 pixel ou diferença fotométrica>25 em cinza uint8. Sem vizinho válido, retornar pixel do alvo.
- [x] Testar deslocamento sintético conhecido e oclusão: caixa permanece na coordenada do alvo; região sem suporte usa alvo, sem NaN ou borda preta artificial.
- [x] Implementar NLM em luminância, h=3, templateWindowSize=7, searchWindowSize=21; preservar crominância do alvo. k=1 segue identidade anterior. Registrar esses valores antes de medir F1, sem grade adicional.
- [x] Resolver bordas NLM sem duplicar frames: fornecer os k frames únicos da janela deslocada, com alvo na posição central da lista da API; demais frames em ordem determinística. Guardar índices cronológicos e permutação usada. NLM agrega candidatos no conjunto temporal, não estima trajetória. Testar que permutar apenas vizinhos preserva resultado dentro da tolerância numérica uint8 de 1 e que o alvo correto é processado.
- [x] Reexecutar o módulo de testes; aceite: todos passam e k par no NLM é recusado.

## Tarefa 2 — Manifesto e leitura de vídeos

**Arquivos:** scripts/temporais/inventario.py, frames.py; scripts/testes/test_temporal_frames.py.
**Interfaces:** `build_inventory(root: Path) -> dict`; `validate_inventory(manifest: dict) -> None`;
`read_window(sample: dict, k: int) -> tuple[list[np.ndarray], int, tuple[int, ...]]`.
Inventário somente lê metadados/caminhos; read_window pode decodificar, nunca alterar fonte.

- [x] Testar IDs repetidos, participantes em duas partições, arquivo ausente e hash divergente: todos recusados; anotação vazia válida diferenciada de ausente.
- [x] Executar unittest desse módulo e observar falhas; implementar inventário dos manifestos do desenho, sem varredura de segredos ou substituição por diretórios parecidos.
- [x] Testar com MP4 sintético de índices visíveis: início/meio/fim, alvo correto, k único e erro de decodificação interrompendo o caso.
- [x] Implementar leitor sequencial com cache de janela limitado; evitar assumir que seek de codec entrega o quadro solicitado. Cache inclui hash do vídeo e versão do decoder.
- [x] Conferir target_index nos índices retornados, dimensões/FPS e duração (k-1)/FPS. Salvar diferenças JPEG/MP4 separadas da avaliação de k.
- [x] Executar `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_frames -v`; aceite: fonte intacta e nenhum alvo omitido.

## Tarefas 3, 4 e 5 — Integrações independentes das famílias

Atualização em18/10/2026: tarefa4 (blobs) concluída.53 testes aprovados,
21 comparações exatas com clássico/recovery/binário em cenas sintéticas;
14 comparações da limiarização reconferidas. Tarefa5 (watershed) pendente.
Evidência: analise/verificacao_temporal_blobs.json e validacao_implementacao_temporal.md.

Estado em18/10/2026: tarefa3 (limiarização) concluída,47 testes aprovados e14
comparações exatas com artefatos nativos em cenas sintéticas. Evidências em
analise/validacao_implementacao_temporal.md e verificacao_temporal_limiarizacao.json.
As caixas do roteiro abaixo permanecem abertas para as tarefas4 e5; não indicam
que blobs ou watershed já receberam a integração.

São três unidades de implementação e aceite, nesta ordem: limiarização, blobs,
watershed. Cada uma depende apenas das tarefas 1–2 e dos utilitários de adaptação;
uma falha no blobs não pode trocar a configuração do watershed.

**Arquivos por tarefa:** scripts/temporais/<familia>.py e scripts/testes/test_temporal_<familia>.py.
**Utilitários aditivos:** algoritmos/classicos/temporal.py e algoritmos/hibridos/temporal.py.
**Interface em cada módulo de família:** `load_reference(reference: dict) -> dict`;
`predict_window(frames: list[np.ndarray], target_index: int, reference: dict, config: dict) -> dict`.
Utilitários recebem `family: str` explícita e validam contra reference/config antes de despachar.

Para CADA família, concluir o ciclo abaixo antes da próxima:
- [ ] Testar referência de outra família recusada, ausência de parâmetros recusada e hash do modelo divergente recusado.
- [ ] Executar `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_<familia> -v` (substituir pelo nome exato da tarefa), confirmando falha antes do código.
- [ ] Implementar agregação→inferência nativa. Clássico usa configuração histórica completa; híbrido usa carregador original registrado em allowlist, sem importar executores. Nenhuma anotação é aceita na assinatura.
- [ ] Testar k=1 contra chamada direta do mesmo detector na MESMA imagem: caixas/classes/escores equivalentes; não comparar JPEG com MP4 para esta identidade.
- [ ] Verificar especificidades: limiarização mantém morfologia e classificação; blobs mantém preprocessamento e adaptação das caixas; watershed mantém segmentação, seeds e pós-processamento.
- [ ] Testar imagem uniforme, saída vazia e geometria limitada ao alvo; módulos de algoritmos não importam scripts.
- [ ] Reexecutar testes da família e os testes existentes relevantes (`test_limiarizacao_hibrida`, `test_arquitetura_hibridos`, `test_watershed_classe0` conforme código afetado). Aceite independente por família, sem treino da base.

## Tarefa 6 — Avaliação, referências e planos de rounds

**Arquivos:** scripts/analise/avaliacao_temporal.py; scripts/temporais/planos.py;
scripts/testes/test_temporal_avaliacao.py e test_temporal_planos.py.
**Interfaces:** `evaluate_predictions(rows: list[dict], annotations: dict) -> dict`;
`paired_bootstrap(rows: list[dict], control_id: str, seed: int = 42) -> dict`;
`freeze_references(inventory: dict, saved_predictions: dict) -> dict`;
`build_round_plan(round_number: int, family: str, variant: str, references: dict, previous: dict) -> dict`.

- [ ] Testar caixas idênticas classe 2 contra GT 0: TP de indivíduo=1 e troca=1; duplicata acrescenta FP; troca com classe1 não pareia; sem casos produz null.
- [ ] Rodar testes novos e `scripts.analise.test_avaliacao_individuos`, confirmar falhas nos contratos novos e preservar avaliador existente.
- [ ] Implementar adaptação ao avaliador, somar contagens antes de F1, nunca média por frame. Saída binária esconde apenas métricas inaplicáveis de subclassificação, não perdas da classe2 anotada.
- [ ] Bootstrap pareado: 2000 reamostragens dos participantes, seed42, percentis 2,5/97,5 de ΔF1 agregado; mesmos participantes e multiplicidades em controle/candidato. Testar controle idêntico→Δ0; replicar frames não aumenta artificialmente número de unidades. Identificar amostra pequena e busca adaptativa.
- [ ] Implementar congelamento a partir SOMENTE dos finalistas de seleção enumerados no desenho; registrar participante/conjunto comum, hashes e ranking reavaliado. Não executar inferência nessa função; dados incompletos impedem congelar.
- [ ] Implementar planos declarativos com k=1 único, IDs/configuração/hash, hipóteses e controles. Empate conforme desenho; ranking mantém empates, desempate só define candidato operacional.
- [ ] Testar tetos: round1<=16 por linha, round2<=12, round3<=7; round4<=300 ajustes globais, round5<=2000; proibir destinos antigos, round fora de0–5 e modelo de outra família.
- [ ] Rodar unittest dos dois módulos; saída: planos reproduzíveis em fixtures, sem materializar rounds reais.

## Tarefa 7 — Treino agrupado e validação por participante

**Arquivos:** algoritmos/hibridos/temporal.py; scripts/temporais/treinamento.py;
scripts/testes/test_temporal_treinamento.py.
**Interfaces:** `fit_individual_filter(records: list[dict], options: dict, family: str) -> dict`;
`fit_development(records: list[dict], plan: dict) -> dict`;
`validate_nested(records: list[dict], plan: dict) -> dict`.
Modelo deve incluir família, atributos/ordem, scaler, grupos, configuração, corte,
NMS, semântica dos rótulos e hashes. Cada família tem modelo próprio.

- [ ] Testar labels originais [0,1,2,3,-1]: positivos de aceitação 0/2, negativos 1/3, ignorar -1; não modificar labels de origem. Recusar treino sem ambas as classes de aceitação e grupos externos.
- [ ] Executar `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_treinamento -v`, confirmar falha; implementar com pipeline/scaler dentro de cada fit.
- [ ] Reutilizar política conservadora features.assign: fundo relativo às anotações apenas sem sobreposição com caixas expandidas50%; arquivo vazio não produz negativos automáticos. Contabilizar fundo como rótulo provisório, não verdade biológica. Não importar revisões de outra família ou novo conjunto sem manifesto.
- [ ] Amostrar fundo por quadro com seed42+group*10000+frame, máximo max(20,3*n_positivos0e2); positivos e aglomerados anotados mantidos. Registrar contagens e objetos únicos, não confundir propostas repetidas com diversidade. Não adicionar mineração nova neste ciclo.
- [ ] Manter extrator/kernel de referência. Quando houver classificador nativo 0/2, preservar sua política e ajustar seus componentes aprendidos somente nos grupos de treino. Quando não existir, usar saída individual_only explicitamente. Não reutilizar cabeça treinada com o grupo externo retido.
- [ ] Implementar round4 LOGO9, C={.1,1,10}, até3 entradas/família; calibrar corte com escores OOF agregados. Testar que métricas após escolher corte são rotuladas exploratórias.
- [ ] Grade de corte: até101 quantis dos escores OOF finitos, incluir0 e sentinelas aceitar/rejeitar tudo; aplicar NMS nativa fixa após corte e escolher F1 de detecção agrupada, não acurácia de candidatos. Empates: C menor, corte mais próximo de0, ordem numérica. Registrar grade efetiva.
- [ ] Implementar round5 LOGO externo9/interno8, escolher entrada/C/corte apenas com escores internos; até1944 fits internos+27 externos+9 completos=1980. Teste com estimador espião prova que o grupo externo nunca chega a fit, scaler, amostragem ou seleção do corte.
- [ ] Testar cache alterando vídeo, janela, atributos, grupos e código: mudanças invalidam chave. Reusar escores round4 no ajuste final apenas com identidade conferida. Não ampliar grade para preencher orçamento restante.
- [ ] Executar testes com dados sintéticos pequenos; verificar contadores de fits de pipeline e cabeças separadamente. Sem treino real nessa tarefa de implementação.

## Tarefa 8 — Executor, imagens e PDFs recuperáveis

**Arquivos:** scripts/temporais/executar.py; scripts/analise/relatorio_temporal.py,
imagens_temporais.py; scripts/testes/test_temporal_execucao.py, test_temporal_relatorio.py.
**Interfaces:** `preflight(plan: dict) -> dict`; `run_round(plan: dict) -> Path`;
`generate_report(batch: Path) -> Path`; `generate_gallery(batch: Path) -> Path`.

- [ ] Testar plano inválido sem chamar detector, orçamento excedido sem fit, batch existente não sobrescrito e falta de anotação sem omissão silenciosa.
- [ ] Executar testes e implementar pré-conferência, escrita atômica de estado, plano congelado, previsões persistidas antes do relatório. CLI nova: `python -m scripts.temporais.executar --plan CAMINHO --preflight`; execução somente com `--run`, mutuamente exclusivo. Sem modo padrão que treina.
- [ ] Guardar resultados/frame-to-frame/<familia>_temporal/roundN/batch__UTC e <familia>_hibrido_temporal para híbridos; modelos em algoritmos/hibridos/modelos/<familia>/temporal/. Reexecução cria tentativa; não alegar retomada parcial ainda não testada.
- [ ] Testar regeneração com detector/fit substituídos por função que lança erro: PDF e galeria ainda devem ser produzidos das saídas salvas.
- [ ] Implementar PDF seguindo estilo existente, F1 agrupado versus k/método, controle, TP/FP/FN, precisão/recall, pequenos, subclasses aplicáveis, participantes, custos e limitações. Usar mesma fonte de contagens do JSON; identificar triagem, OOF, aninhado e painel.
- [ ] Implementar galeria com GT à esquerda/detecção à direita, cores por classe e informação explícita quando saída for individual_only; navegação por configuração/vídeo/quadro, terceiro painel opcional da imagem combinada.
- [ ] Testar links locais Windows com espaços, Unicode e barras; reconciliar números do PDF com fixture, renderizar e inspecionar todas as páginas usando skill PDF. Falha visual mantém estado documentação_pendente.
- [ ] Rodar testes dos dois módulos; aceite: fixture completa, reprodutível e sem código dentro dos resultados.

## Tarefa 9 — Seleção, congelamento e vídeos visíveis

**Arquivos:** scripts/temporais/videos.py; scripts/testes/test_temporal_videos.py.
**Interfaces:** `select_video_candidates(plan: dict, image_results: dict) -> dict`;
`freeze_selection(selection_results: dict, references: dict) -> dict`;
`render_video(plan: dict, predictions_path: Path, destination: Path) -> dict`.

- [ ] Testar candidato ausente, origem final tentando entrar na seleção e modelo alterado após congelamento: recusar antes de inferir.
- [ ] Implementar seleção de até2 temporais nas imagens, vídeos de seleção de k=1+melhor temporal por linha, congelamento pelo F1 agrupado; empate favorece k=1. Relatar se nenhuma alternativa melhora.
- [ ] Renderizar MP4 sobre alvo original com caixas, legenda, quadro e configuração; duração/FPS correspondem à fonte. Exportação pode recodificar para codec reproduzível, sempre registrando encoder, sem tocar original.
- [ ] Testar vídeo sintético decodificável, quantidade de frames, primeiro/último quadro e overlay; links no índice HTML funcionam. Interrupção deixa arquivo parcial identificado, jamais estado concluído.
- [ ] Testar teto seleção12 condições*5850=70200 inferências e final12*5910=70920; até48 MP4 por fase. Imagens de seleção: até18 condições*60=1080 inferências adicionais. Painel histórico: até18*45=810, separado do orçamento de rounds.
- [ ] Rodar `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_videos -v`; abrir vídeo de fixture para inspeção visual. Não iniciar vídeos reais por implementar o exportador.

## Tarefa 10 — Aceite técnico e preparação do round0

**Arquivos:** analise/validacao_implementacao_temporal.md (a criar), estado_pesquisa.md;
planos experimentais gerados por scripts/temporais/planos.py somente quando autorizado.

- [ ] Rodar `.venv/Scripts/python.exe -m unittest discover -s scripts/testes -p 'test_temporal_*.py' -v` e regressões relevantes já identificadas; documentar comando/resultado real.
- [ ] Fazer revisão de cobertura: cada requisito do desenho tem teste ou inspeção material; não chamar testes sintéticos de validação científica.
- [ ] Preparar inventário dos seis controles; reavaliar previsões históricas agrupadas apenas no escopo autorizado do round0, em saídas novas. Conferir mesma seleção antes de escolher campeão.
- [ ] Planejar piloto de round0 com menor frame válido de cada um dos nove participantes; seis controles, até54 inferências. Medir tempo/espaço e comparar k=1 com chamada direta; conferência MP4/JPEG visual separada. Não executar até autorização do round0.
- [ ] Congelar plano round0 com hashes, parâmetros efetivos, hipóteses, IDs, entradas/saídas e orçamento; executar pré-conferência somente no escopo autorizado.
- [ ] Entregar código implementado/testado separadamente de round0 preparado/executado, PDFs conferidos e aprovação científica. Não criar commits por completar uma tarefa.

## Sequência experimental após implementação — autorização separada

1. round0 valida cadeia, geometria, controles, artefatos e custo; não exige F1 mínimo.
2. round1 até96 condições/12768 inferências; round2 até72/9576; round3 até42/5586.
3. round4 treina apenas híbridos, até300 ajustes; clássicos conservam shortlist e
   recebem documento de continuidade, sem simular treinamento inexistente.
4. round5 confirmação: até2000 ajustes; clássicos usam seleção interna por grupo
   sobre caixas salvas. Painel histórico somente após fechar shortlist.
5. Imagens de seleção → vídeos de seleção → congelamento → vídeos finais.
   k=1 e alternativa temporal permanecem visíveis, mesmo quando não há ganho.

Ao fechar cada round: contagens previstas/concluídas reconciliadas, caixas e
métricas conferidas, PDF gerado e todas as páginas inspecionadas, galeria aberta,
análise por participante e pequenos, plano do próximo contraste fundamentado.
Não expandir parâmetros após consultar o final. Falha documental não exige novo fit.

## Conferência deste plano

Preparado em 18/10/2026: interfaces nativas e avaliador lidos; arquitetura e
contratos de treino conferidos no código. Os caminhos novos acima são propostas
de implementação. Nenhum módulo novo, teste, modelo, round, PDF ou vídeo foi executado.
Revisão própria: cobertos k par/bordas, NLM com alvo deslocado, troca0/2, binário,
partições, orçamento, recuperação de relatório, controles e visualização final.
Graphiti indisponível nesta sessão; aprovação registrada nos documentos locais.
