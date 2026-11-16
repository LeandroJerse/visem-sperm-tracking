# Ciclo de pequenos — plano de implementação e execução

> Para implementação: aplicar superpowers:executing-plans tarefa a tarefa.

**Objetivo:** testar recuperação espacial e filtragem de pequenos em seis linhas
separadas, priorizando F1 de localização 0+2.
**Arquitetura:** módulos públicos de cada família preservados, extensões opt-in;
nenhum ensemble entre famílias. Scripts orquestram, algoritmos inferem sem GT.
**Stack:** Python do projeto, NumPy/OpenCV/scikit-image/scikit-learn e geração
de PDFs existente; sem instalação ou atualização nesta etapa de planejamento.
**Desenho:** [desenho_pequenos_20261019.md](desenho_pequenos_20261019.md).
**Situação:** aprovado pelo pesquisador em 19/10/2026; round0 concluído nas seis linhas e auditado (21 testes, 1197 avaliações/imagens, 6 PDFs, 30 páginas conferidas). Execução registrada em `execucao_pequenos_20261019.md`. Rounds1–5 ainda não executados neste ciclo.

## Organização proposta e identidade

Novo ciclo identificado por pequenos_20261019, round0 a round5. Não reutilizar o
índice temporal como índice ativo deste ciclo. Não mover ou apagar artefatos antigos.
Saídas: resultados/frame-to-frame/<familia>[_hibrido]_pequenos/roundN/batch__<UTC>/.
Vídeos: resultados/videos/<familia>[_hibrido]_pequenos/{selecao,final}/batch__<UTC>/.
Modelos: algoritmos/hibridos/modelos/<familia>/pequenos/cycle_20261019/.
Planos/análises: analise/. Scripts: scripts/pequenos/ e scripts/analise/.
Esses destinos foram aprovados com o plano. Round é sempre round0, round1 etc.;
ID do ciclo fica no manifesto.

## Controles e elegibilidade

Ler referencias_temporais_20261018.json e os seis congelamento.json registrados
em congelamento_temporal_20261018.json. Conferir referências e fontes reais;
não deduzir configuração do nome da pasta. Preservar as versões históricas e
seus pesos. Modificar um módulo carregado por modelo antigo pode invalidar seus
runtime_hashes: não reescrever hashes para forçar carregamento. Usar snapshot
histórico verificado para reprodução, e pesos novos versionados para o pipeline
novo. Previsões salvas só são controle quando dados e semântica coincidem.

O bloco de treino por participante é o do desenho. Inventário e anotações não
mudam. O manifesto round0 precisa descrever suporte 0/2 por participante e fold,
IDs dos 133 alvos e exposição histórica. Não ampliar a amostra em função de F1.

## Sequência e orçamento máximo

| Etapa | Comparação | Limite por linha |
|---|---|---|
| round0 | Reproduzir controle espacial e referência congelada; decompor perdas por estágio | 2 condições, deduplicadas, 133 alvos |
| round1 | Seis ramos de propostas e controle, k1 | 7 condições ×133 |
| round2 | Até dois perfis ×3 geometrias, mais controles | 8 condições ×133 |
| round3 | SVM reajustado para controle e até três perfis espaciais; clássicos medem os mesmos perfis sem SVM | 4 condições ×133 |
| round4 | Fatorial proposto no desenho: propostas ×entrada ×pesos | 8 híbridas ou 4 clássicas ×133 |
| round5 | Avaliação aninhada da shortlist: controle e até três candidatas | 4 condições; 9 folds externos |

O controle de referência congelada pode ser lido da saída anterior apenas se
mesmas entradas/hashes/semântica; caso contrário, conta no orçamento e no plano.
Para caber no teto, remover duplicatas e depois a candidata de menor prioridade,
nunca omitir o controle. Não preencher a grade só para consumir orçamento.

Round1/2: usar cobertura não exclusiva por classe e número de propostas apenas
para shortlist exploratória. Selecionar até dois perfis por linha: primeiro maior
cobertura agrupada, segundo maior cobertura da classe 2 ainda não escolhido;
empates por menos propostas e ID. Publicar a fronteira cobertura/custo. Isso não
é promoção por F1 e não prova desempenho final. Pesos legados aplicados a novos
candidatos nesses rounds são diagnóstico de transferência, não comparação
definitiva de SVM treinado adequadamente.

Round3: C em 3 valores ×9 folds ×4 condições =108 fits, mais até4 ajustes
completos por híbrido: máximo336 nos três híbridos. Round4: máximo
3×(8×3×9+8)=672 fits. Round5: teto conservador, sem cache,
3 famílias ×4 condições ×3 C ×(9×8 internos +9 externos)=2916 fits,
mais até12 ajustes completos =2928. Total máximo3936 ajustes de pipeline.
Contar cabeças de subtipo separadamente; deduplicação/cache pode reduzir fits.
Não repetir ajustes completos já equivalentes. Revisão de teto exige plano novo,
nunca expansão automática após resultado ruim.

Até round4: máximo 23142 avaliações condição/alvo nas seis linhas (inclui teto
8 também nos clássicos para cálculo conservador). Avaliação de candidatos nos
folds usa cache de atributos com hashes e não significa nova inferência de imagem.
No round5, até4 perfis fixos, incluindo controle, selecionados no desenvolvimento;
as decisões e C/corte dentro de cada fold usam só treino interno. Como a shortlist
foi explorada com todos os grupos de desenvolvimento, chamar estimativa aninhada
de exploratória, sem alegar remoção completa do viés de busca de propostas.

Pré-conferência estima memória, candidatos e armazenamento; não prometer duração
com base em tempo concorrente anterior. Piloto round0 encerra em 133 alvos,
com plano e relatório. Erro estrutural pausa a linha; não cria diagnóstico infinito.

## Regras operacionais fechadas após revisão

**Dois controles:** referência congelada reproduzida no round0 e mantida como
âncora salva. Nos rounds1–5, a vaga de controle de busca é configuração legada
espacial k1, reajustada a partir do round3. Nos painéis externos reaparecem
ambos: referência congelada e controle reajustado. Promoção exige superar os
dois em F1 agrupado de seleção; empate conserva referência. Eles não são
intercambiáveis nem são chamados ambos de reprodução dos pesos históricos.

**Transições:** round2 recebe os dois perfis do round1. Para round3, escolher
até três geometrias entre as seis candidatas do round2: líder de cobertura
agrupada, líder classe2 distinto, próximo agrupado; empates por menos propostas
e ID. Adicionar controle espacial em quarta vaga. A melhor proposta espacial
do round4 é a maior F1 agrupada OOF aparente entre candidatas do round3; nos
clássicos, F1 agregado de desenvolvimento. Empates conservam posto e ID estabiliza.
Round5 recebe controle espacial e três melhores condições distintas do round4
por F1 OOF aparente; desempate por menor k, peso1, ID. Shortlist/hashes congelados
antes dos folds externos. Não escolher um ID por seu F1 externo no round5.
Seleção em imagens avalia a shortlist inteira mais referência legada (até cinco
condições); aos vídeos vai a melhor não controle, mesmo que perca, para registrar
comparação negativa. Não existe vaga adicional de controle dentro do teto de quatro
da busca: a âncora congelada é comparada separadamente nos painéis.

**Reprodução histórica:** antes de editar fontes, validar runtime_hashes e o
manifesto de archives temporal. Copiar fontes de algoritmos para
algoritmos/hibridos/historico/controles_pequenos/<hash>/runtime/algoritmos/,
preservando estrutura relativa e __init__.py. Novo worker
scripts/pequenos/controle_historico.py roda em subprocesso importando algoritmos
exclusivamente desse snapshot. Verifica SHA de pesos, versões, fontes e origem
dos módulos importados. Chama inferência do snapshot com caminhos absolutos;
não chama o FrozenPredictor antigo com ROOT no checkout modificado. Nenhuma
validação de hash é dispensada, nem metadados históricos alterados. Snapshot
incompleto bloqueia a preparação. Preferir replay de caixas já salvas quando
conjunto, hashes e configuração coincidirem, especialmente nos painéis.

Transferência diagnóstica round1/2: o worker recebe caixas novas, extrai os
atributos com descritor histórico e aplica scaler/cabeças/corte congelados;
identificar como propostas novas + filtro antigo. Não é reprodução integral
do detector legado. Testar equivalência quando recebe as próprias caixas legadas.
GT fica fora desse worker. Modelos novos nunca usam hashes dos antigos.

**Testes adicionais obrigatórios:** worker recusa import do checkout modificado,
snapshot incompleto e pesos/versões divergentes; replay de controle exato.
Supressão clássica preserva caixas legadas, ignora scores incompatíveis e
ordena novas caixas canonicamente. Cada transição de shortlist tem fixture
de empate, ausência de candidata e deduplicação; nenhum controle é omitido.

Suporte classe2 conferido nas saídas anteriores de desenvolvimento: 11:0,
15:8, 19:2, 21:31, 22:0, 23:3, 35:24, 36:15, 60:10 (93 total). Isso não
é o conjunto final: suas 2936 ocorrências estavam somente no participante82.

## Tarefas verificáveis (a implementar após aprovação)

### 1. Referências, contratos e plano round0

Arquivos novos: scripts/pequenos/planos.py, scripts/pequenos/__init__.py,
scripts/testes/test_pequenos_planos.py. Reutilizar leitor scripts/temporais/frames.py
e avaliador scripts/analise/avaliacao_individuos.py sem alterar sua métrica.
Contrato novo: build_plan(round_number: int, family: str, variant: str,
references: dict, previous: dict | None) -> dict; validate_plan(plan: dict) -> None.

- [x] Testar recusa de participante final no treino, origens ausentes/hash alterado,
  famílias misturadas, orçamento excedido e condição sem parâmetros efetivos.
- [x] Implementar manifestos com cycle_id, dados/folds, caminhos, parâmetros,
  orçamento, hipóteses, identidades de código e ambiente.
- [x] Executar pré-conferência; salvar plano legível e JSON coerentes. Depois da aprovação, executar round0 completo conforme registro.

### 2. Propostas espaciais por família e geometria

Arquivo novo: algoritmos/classicos/pequenos.py com generate_proposals(image,
family: str, config: dict) -> dict. Retorna boxes Nx4 em xywh, source_ids e
masks/diagnostics opcionais; não aceita anotações. Helpers por família internos,
sem importar scripts. recover_boxes(boxes, image_shape, scale: float) -> ndarray
aplica escala central, clipping e recusa degeneração sem caixa fictícia.
Integrar opt-in em algoritmos/hibridos/limiarizacao.py, blobs.py, watershed.py;
sem a chave pequenos, executar exatamente o caminho anterior. Não refatorar
históricos para uniformizar interfaces neste ciclo.

- [ ] Testes em scripts/testes/test_pequenos_propostas.py: imagem uniforme,
  pontos pequenos, indivíduos próximos, bordas, máscara vazia, duplicatas,
  erro de configuração e teto de candidatos. Fixtures distintas por família.
- [ ] Testes test_pequenos_geometria.py: escala1 preserva coordenadas,
  clipping, caixa inválida e exemplo sintético em que reduzir piora IoU.
- [ ] Demonstrar falha antes da implementação e aprovação após; integração
  sem opção ativa reproduz caixas/classes/escores legados, não apenas quantidade.
- [ ] Gerar auditoria por GT, só no avaliador: nenhuma proposta IoU>=0,5;
  proposta válida perdida no filtro; mudança para classe1; perda em NMS;
  conflito de pareamento. Esses estágios podem ter interação: registrar
  conjuntos por etapa e não somar perdas não exclusivas como causas aditivas.

### 3. Treinamento e validação agrupada

Novos scripts/pequenos/treinamento.py e algoritmos/hibridos/treino_pequenos.py.
Contrato: fit_filter(records: list[dict], options: dict, family: str) -> dict.
Records têm group, split, frame, boxes, features, labels, matched_gt_id e hashes;
fonte do descritor/ordem e semântica de labels constam no modelo. Inferência recebe
somente imagem/modelo e usa o gerador da própria família. Reutilizar contratos
do treinamento temporal sem chamar runner com referências/cycle_id hardcoded.

- [ ] Testes test_pequenos_treino.py: scaler só no fold; multiplicador2 apenas
  positivos GT2 no SVM binário; classificação inalterada; classe2 ausente sem
  buscar dados externos; binário degenerado recusado; ID de cache inclui pesos,
  proposta, geometria, dados, grupos, fontes e versões.
- [ ] Testes test_pequenos_folds.py: nenhuma anotação/score externo escolhe
  proposta, C ou corte no fold interno; saída OOF cobre IDs exatamente uma vez.
- [ ] Salvar contagens por GT e participante, sample_weight efetivo, convergência,
  parâmetros, folds, margens, cortes, modelos e hashes por família.
- [ ] Registrar C/corte escolhido, baseline reajustado e congelado separadamente.

### 4. Executor e documentação por round

Novos scripts/pequenos/executar.py e scripts/analise/relatorio_pequenos.py;
testes scripts/testes/test_pequenos_execucao.py e test_pequenos_relatorio.py.
Contrato: execute_plan(plan_path: Path) -> Path; report_batch(batch: Path) -> dict.
Reutilizar escritor de mídia e galerias; não reutilizar texto que chame escala
espacial de k temporal. Campos k e escala_da_caixa permanecem distintos.

- [ ] Testar fechamento recusando IDs incompletos/duplicados e hash divergente.
- [ ] Testar regeneração de PDF/galeria com fit e inferência proibidos por mocks.
- [ ] Gerar automaticamente por round: plano/execução/predições/pares/resumo,
  métricas, modelos pertinentes, galeria e PDF. Gráficos F1 0+2, precisão/recall,
  classe2 com denominador, classe0, classificação aplicável, participantes,
  custo e perdas por estágio. Imagens anotadas à esquerda e detecções à direita.
- [ ] Renderizar e inspecionar todas as páginas; falha documental deixa lote
  pendente sem repetir treino. Marcar OOF aparente, nested exploratório e externo.

### 5. Rodadas, seleção e vídeos

Novo scripts/pequenos/painel.py; reusar PlayableWriter e stream_windows de
scripts/temporais/videos.py. Não reutilizar frozen models com código incompatível.

- [ ] Executar round0, analisar e documentar; só então materializar cada plano
  round1–round5 com a análise anterior, mantendo os tetos e contrastes definidos.
- [ ] Após round5, avaliar no máximo dois controles e três candidatos nas 60 imagens
  de seleção. Treinar modelos finais somente com os nove grupos de desenvolvimento.
- [ ] Levar dois controles e uma candidata por linha aos vídeos de seleção: 5850
  quadros/condição, até72 MP4 no total. Promoção exige superar os dois em F1 agrupado; pequenos como
  diagnóstico obrigatório. Não reabrir busca após ver esse painel.
- [ ] Congelar parâmetros, pesos e decisões das seis linhas antes de qualquer
  vídeo final; candidato perdedor continua apenas para comparação visual.
- [ ] Painel final histórico: mesmos5910 quadros/condição, até72 MP4; sem ajuste.
  Se não houver candidata válida, exportar apenas controles, sem inventar vitória.
- [ ] Validar índices/anotações/FPS/decodificação, hashes e total planejado;
  amostras visuais dos vídeos e todas as páginas dos PDFs. Escolher exemplos
  ilustrativos depois da avaliação sem usá-los como seleção de modelo.

## Comandos e encerramento

Os módulos novos são contratos A IMPLEMENTAR; nenhuma CLI experimental existe
por este documento. Após criar cada teste, usar o comando real padrão do projeto:
.venv/Scripts/python.exe -m unittest scripts.testes.test_pequenos_<modulo> -v,
substituindo pelo nome implementado. Não executar curingas fictícios como módulo.
Não criar commits automaticamente. Sem novas dependências salvo necessidade justificada.

Encerrar com contagens esperadas/concluídas, PDFs inspecionados, índice navegável,
comparação com controles sob a mesma métrica/amostra, perda ou ganho dos pequenos,
exposição histórica e estado da pesquisa atualizado. Resultado negativo é válido;
não ampliar busca no painel final nem apagar resultados anteriores.
