# Validação da implementação temporal

## Fechamento verificável — 19/10/2026

Todos os 60 lotes auditados; 315 páginas de PDFs de lote e quatro da síntese inspecionadas. Executor terminou com código 0 antes da pausa. Recontagem do último lote preservou resumo byte a byte. Retomada concluiu registros, hashes e documentos sem inferência ou treinamento.

Evidências: auditoria_ciclo_temporal.json, proveniencia_pdfs_temporais.json, limites_texto_pdfs_temporais.json, conferencia_links_galerias_temporais.json, conferencia_arquitetura_temporal.json e congelamento_temporal_20261018.json. Fontes/entradas dos PDFs e geradores arquivados verificados; não há fontes Python nos lotes.

Correção do gerador promovida após terminar o executor; dois testes de relatório passaram. Suite no checkpoint: 59 testes. Seis PDFs round0 tiveram a página vazia removida, mantendo pixels de conteúdo e plano/resumo. Consolidador novo: scripts/analise/consolidar_temporal.py, sem chamadas a treino/inferência.

Vídeos decodificados integralmente para quantidade/FPS, inspeção visual por amostragem. Não alegar revisão manual de todos os frames nem teste interativo dos filtros das galerias. Conclusão técnica é distinta do aceite científico.

## Histórico de checkpoints (preservado)

## Conferência durante round2 — 18/10/2026

Ajuste subsequente do orçamento dos vídeos: OpenCV até4threads, com
9 comparações de pixels NLM/fluxo e18 comparações dos seis detectores exatas
entre2/4threads em três alvos de desenvolvimento. NLM ~32% mais rápido
nessa medição indicativa concorrente. Evidência:verificacao_threads_temporais.json;
script:scripts/testes/verificar_threads_temporais.py. Sete testes de vídeo
passaram após a atualização. Metadados de execução registram todos os limites.

Verificação após os ajustes de PDF e concorrência: `.venv/Scripts/python.exe
-m unittest discover -s scripts/testes -p test_temporal_*.py -q`:55 testes
aprovados em10,798s. Evidência de software, não de desempenho científico.

Atualização operacional, anterior aos vídeos reais: até quatro linhas paralelas,
uma por oito CPUs lógicas, em vez das duas inicialmente previstas. Máquina:
32 CPUs lógicas,63,7GiB RAM total,23,0GiB disponíveis na conferência. OpenCV2,
BLAS1 e dois encoders de2threads por trabalhador; índice escrito só pelo pai.
Teste de orçamento falhou antes da implementação e sete testes de vídeo
passaram depois, incluindo criação real dos quatro processos. Esta mudança não
altera condições, dados ou orçamento de inferências. O cache estrito de atributos
inclui scripts/temporais e pode recomputar atributos após a alteração; isso é
intencional, sem reutilização de identidade divergente.
Fixtures dos PDFs final/aninhado renderizadas e todas as páginas inspecionadas
em tmp/qa_pdf_temporal_jlq9i559; não são resultados de experimentos reais.

Os seis round1 e os quatro primeiros round2 terminaram. Auditoria dos primeiros
15 batches verificou 17.610 imagens referenciadas, sem arquivos ausentes.
Controles repetidos: 586 quadros com caixas/classes/escores/anotações exatamente
iguais a round1. PDFs dos quatro primeiros round2 inspecionados integralmente.
PDF final agora destaca o vencedor congelado, não o maior F1 pós-hoc; seleção
aninhada aparece como estratégia variável por fold, sem representar k fictício.
Teste do vencedor congelado falhou antes da implementação; oito testes de
relatório/vídeo passaram depois. Nenhuma predição foi alterada por essa correção.
Abertura automática de HTML file:// foi recusada pela ferramenta de navegador;
não houve contorno por outro canal. Links conferidos no disco e PNG/PDF vistos
diretamente; interação dos filtros no navegador permanece não verificada.

## Execução integral autorizada — 18/10/2026

Fechamento computacional dos36rounds:1224ajustes de pipeline (252+972),
sem alterações dos originais. Auditorias verificaram hashes, grupos disjuntos,
contagens do StandardScaler e ausência de limite de iterações atingido.
59testes passaram em11,766s após testes RED/GREEN do agendamento paralelo
das imagens e da barreira: todas as seis escolhas congeladas antes do final.
Apenas orquestração foi alterada após os fits; os hashes de inferência dos
modelos são preservados. Relatórios agora incluem gráficos por participante,
matriz0/2 aplicável, decisões por fold dos clássicos e fontes do gerador
arquivadas em scripts/historico/relatorios_temporais.

33PDFs atualizados sem modificar plano/resumo/treino/seleção congelados,
conferidos byte a byte. Lista em padronizacao_pdfs_temporais.json. Reinspeção
visual em andamento; página branca final nos seis PDFs round0 pendente de
remoção ao fechar documentação. Não equivale a falha nas métricas.

Revisão global independente (modelo gpt-6-astra): três achados materiais
corrigidos em uma passada. Testes reproduziram falha antes da correção:
conjunto incompleto de quadros, desempate ignorando menor k, identidade de
cache sem checagem atual dos dados/dependências clássicas. Agora fechamento
reconcilia todos os IDs antes de escrever; o cache verifica conteúdo atual e
inclui fontes clássicas, leitor e versões; seleção usa F1, k1, menor k e ID,
seguida dos parâmetros internos. Suite completa: 49 testes passaram.
Nenhum resultado já contado perdeu quadros na auditoria inicial; a proteção
impede publicação acidental de resultados parciais. Auditoria integral seguirá.

- Tarefa5 implementada: watershed clássico/híbrido separado; 14 comparações
  k1 exatas em `verificacao_temporal_watershed.json`.
- Tarefas6–9 implementadas e sob revisão global: planos determinísticos,
  métricas agrupadas, treino0/2, LOGO/nested LOGO, artefatos recuperáveis e vídeos.
  Suite `unittest discover -s scripts/testes -p 'test_temporal_*.py' -v`:
  46 testes passaram; não equivale a aceite científico dos resultados.
- Teste de caminhos Unicode revelou falha do cv2.imread no Windows; troca
  por imdecode/fromfile e imencode/tofile passou. PDF/galeria regenerados
  na fixture com fit/inferência proibidos por mocks.
- Ruling: cache compartilhado somente para imagens temporais idênticas,
  nunca para modelos entre famílias. Chave inclui pixels, vídeo/índices,
  parâmetros efetivos, OpenCV e hash do agregador. PNG sem perdas verificado
  por hash. Seis comparações entre inferência direta e imagem preparada exatas.
  Benefício: não recalcular fluxo óptico seis vezes; custo de leitura não
  deve ser apresentado como benchmark isolado do algoritmo.
- Ruling: manter seleção aninhada explicitamente exploratória: shortlist
  já usa o desenvolvimento completo; folds não apagam essa exposição.
- NMS após corte e filtragem de NMS pré-computado produziram resultados
  idênticos na fixture. Avaliador rápido de calibração conferido em 40 casos
  contra o avaliador oficial; relatório final sempre usa o oficial.
- Ruling: orçamento de fits é global por etapa (300/2000), com caches
  identificados por conteúdo; cabeças SVM são contabilizadas separadamente.
- Seis round0 concluídos; 18 páginas iniciais conferidas em contato visual.
  Round1 em execução. Treino e vídeos reais ainda pendentes neste registro.
  Índice: `resultados/ciclo_temporal_20261018.json`.

Fontes metodológicas consultadas: documentação oficial scikit-learn sobre
[validação aninhada](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html)
e [grupos](https://scikit-learn.org/stable/modules/cross_validation), artigo
[IPOL sobre denoising temporal](https://www.ipol.im/pub/art/2018/224/).
Motivam contrastes e separação dos participantes; não demonstram ganho neste dataset.

Pesquisa adicional durante round1: [Zhu et al., 2021](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/ipr2.12316)
propõem segmentação de cabeças com informação de borda multiescala e tratamento
de agregações. É uma hipótese pertinente para limitações de propostas pequenas,
mas o trabalho também filtra objetos sem cauda visível: esse critério não pode
ser transplantado para nossas anotações sem alterar o objetivo de avaliação.
Não se adotou esse filtro. Mudanças multiescala exigem contraste próprio após
isolar o efeito de k; resultados do artigo não são F1 desta base.

## Atualização — tarefa4 concluída em 18/10/2026

Autorização: integração temporal do blobs, clássico/híbrido separados e
identidade k=1. Task 4: complete; watershed e tarefas posteriores pendentes.
Criados scripts/temporais/blobs.py, scripts/testes/test_temporal_blobs.py e
scripts/testes/verificar_temporal_blobs.py. Adaptadores temporais em
algoritmos/classicos/temporal.py e algoritmos/hibridos/temporal.py ampliados
por despacho explícito de família; nenhum detector nativo/modelo foi alterado.

Clássico preserva preprocessamento, método SimpleBlob/escala, parâmetros e
adaptação de caixas. Híbrido preserva rotas separadas para blobs genérico,
blobs_recuperacao e blobs_classe0. Não usar carregador genérico em recovery;
testado erro dessa troca antes de executar a inferência. Loader/model schema,
família, referência, configuração e hashes são conferidos.
O binário histórico conserva código previsto0 e escores originais. Metadados
explicitam individual_only e training_target_classes=[0]: ele não distingue
0/2 e não é apresentado como modelo retreinado para os dois tipos. Essa
adaptação futura pertence à tarefa de treinamento, não à identidade temporal.

TDD: módulo ausente falhou antes da implementação; teste de desvio recovery
para genérico falhou antes da inclusão da guarda. Revisão independente estática
sem achados materiais. Cobertura adicional para hash inválido foi incorporada;
recovery também foi verificado com artefato real sobre cenas sintéticas.

Comando de regressão:
`.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_blobs scripts.testes.test_temporal_limiarizacao scripts.testes.test_temporal_frames scripts.testes.test_temporal_agregacao scripts.testes.test_limiarizacao_hibrida.SegmentationTests scripts.testes.test_arquitetura_hibridos scripts.analise.test_avaliacao_individuos -q`.
Resultado:53 testes aprovados. Inclusos k1/k3 idêntico no clássico, saída vazia,
preservação de classes/escores, isolamento, validação de parâmetros e hashes.

`.venv/Scripts/python.exe -m scripts.testes.verificar_temporal_blobs`:
21 comparações exatas em sete cenas sintéticas (incluindo vazia) por referência:
clássico s052, controle recovery s000 e binário s002 do batch
20261006T172901590925Z. Caixas/classes e escores híbridos idênticos ao nativo.
Contagens respectivas: [3,0,3,0,3,0,0], [4,0,4,0,4,0,0], [4,0,4,0,3,0,0].
Saída: analise/verificacao_temporal_blobs.json. Referências usadas para
compatibilidade, não nova seleção por F1. Nenhuma imagem real foi avaliada.

Verificador de limiarização reexecutado após alterar utilitários compartilhados:
14 comparações exatas preservadas. Não houve treinamento, round, PDF de round
ou medição de F1. Próxima unidade: tarefa5, integração temporal do watershed.

## Atualização — tarefa3 concluída em 18/10/2026

Autorização: integração temporal da limiarização, clássico e híbrido separados,
verificando identidade k=1. Task 3: complete. Tarefas4–10 permanecem pendentes.

Arquivos novos:
- algoritmos/classicos/temporal.py: agregação seguida da detecção clássica nativa.
- algoritmos/hibridos/temporal.py: agregação seguida da inferência híbrida nativa.
- scripts/temporais/limiarizacao.py: referência, hashes, carregamento permitido
  explicitamente e despacho; rejeita outras famílias e variantes incompatíveis.
- scripts/testes/test_temporal_limiarizacao.py: testes sintéticos da integração.
- scripts/testes/verificar_temporal_limiarizacao.py: comparação reproduzível
  com referências salvas, somente em cenas sintéticas.

Módulos originais, modelos salvos e bases não foram alterados. Adaptadores novos
não importam executores. Configuração nativa, incluindo morfologia, corte SVM e
classificação, permanece intacta. Não há classe obtida de anotação na inferência.
Referências têm hash da configuração; híbridos verificam hashes do modelo e dos
metadados antes do carregamento nativo, que também confere proveniência/versões.
Mudança de configuração após carregamento é recusada. Clássico não inventa escore
SVM: retorna scores=None; híbrido preserva as margens originais.

TDD: falha inicial por módulo scripts.temporais.limiarizacao inexistente; após
implementação os testes passaram. Verificadas saídas vazias, várias frames
idênticas, geometria, classes, ausência de mutação, família/loader incorretos,
parâmetros ausentes, hash divergente antes da desserialização e dependências.

Comando de regressão:
`.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_limiarizacao scripts.testes.test_temporal_frames scripts.testes.test_temporal_agregacao scripts.testes.test_limiarizacao_hibrida.SegmentationTests scripts.testes.test_arquitetura_hibridos scripts.analise.test_avaliacao_individuos -q`.
Resultado:47 testes aprovados. Revisão independente estática sem achados materiais.

Comando de compatibilidade real de artefato, SEM imagens da base:
`.venv/Scripts/python.exe -m scripts.testes.verificar_temporal_limiarizacao`.
Evidência: analise/verificacao_temporal_limiarizacao.json.
Sete cenas sintéticas, inclusive vazia, por referência:14 comparações exatas.
Clássico s068 teve contagens [3,1,3,1,1,1,0]; híbrido s017 do batch de seleção
20261005T203812339611Z teve [4,2,4,3,4,2,0]. Caixas/classes iguais ao nativo;
escores híbridos também exatamente iguais. Modelo salvo apenas carregado,
sem fit. Estas referências verificam compatibilidade: não são uma nova seleção
dos melhores pela métrica agrupada, que continua pendente no round0.

Não houve treino, round real, consulta às imagens finais ou medição de F1.
Famílias blobs/watershed não foram integradas nesta etapa. Próxima unidade:
tarefa4, integração temporal do blobs com o mesmo contrato e testes k=1.

## Atualização — tarefa2 concluída em 18/10/2026

Autorizado: leitor de vídeos e conferência dos frames, índices e anotações.
Task 2: complete. Nenhum detector, treinamento ou round real executado.
Código novo em scripts/temporais/{frames,inventario,conferir}.py e __init__.py;
testes em scripts/testes/test_temporal_frames.py. Não há fontes em resultados/.

Leitor sequencial sem seek de codec, com cache limitado a nove frames de um
único vídeo; volta ao início quando necessário. Chave inclui conteúdo do vídeo,
versão e build do decoder. Hash é verificado também em acertos de cache;
leituras devolvem cópias, e falha de decodificação interrompe sem repetir quadro.
Índices são zero-based; fps/dimensões/quantidade de frames devem coincidir com
o inventário. O leitor recebe índices e metadados, sem depender de anotações.

Inventário reúne os quatro manifestos existentes; valida arquivos, hashes,
partições, cobertura dos participantes e contagens, caixas YOLO normalizadas
e classes0/1/2. Arquivo ausente é erro; arquivo vazio válido não vira erro nem
negativo confiável automaticamente. Não modifica ou corrige anotações.

### Evidência experimental de integridade, sem detecção

Comando: `.venv/Scripts/python.exe -m scripts.temporais.conferir`.
Saídas: resultados/conferencia_temporal/batch__20261018T144903670203Z/.
- inventario.json: captura inicial dos metadados, caminhos e hashes.
- inventario_validado.json: mesma lista de amostras/vídeos, com perfil aprovado
  explícito e validação completa após o reforço apontado na revisão.
- conferencia.json: comparação dos238 alvos com janelas de9 frames reais.
- conferencia_maior_diferenca.png: JPEG à esquerda, quadro MP4 à direita,
  amostra19:200; inspecionada visualmente, sem deslocamento evidente.

Conferidos20 vídeos por metadados/hash,238 imagens (133 treino,45 painel
histórico,60 seleção) e11.760 arquivos de anotação dos vídeos de seleção/final.
Em todos os238 casos, o alvo indicado teve o menor MAE na janela comparada;
nenhum vizinho teve diferença menor. Maior MAE alvo/JPEG:1,435115 em escala0–255.
Essa diferença não é F1, não prova completude biológica das anotações e não
implica igualdade pixel a pixel. Os pixels dos vídeos finais não foram avaliados;
somente seus metadados, hashes e anotações foram conferidos nesta etapa.

### Testes e revisão

Primeira execução: ModuleNotFoundError antes da implementação (TDD).
O temporário padrão do sandbox impediu VideoWriter de abrir o MP4 sintético;
fixtures passaram a usar subdiretórios temporários exclusivos em tmp/ do projeto.
Nenhuma fonte original foi afetada; fixtures são removidas pelo TemporaryDirectory.

Revisão independente encontrou validação incompleta de inventário serializado
(sources/videos) e falta de exigência de todos os participantes. Ambos corrigidos;
teste da primeira lacuna falhou antes da correção e passou depois.
O build_inventory foi exercitado pela conferência real somente leitura;
os testes unitários usam vídeos sintéticos, incluindo erro de decode injetado.

Comando final: `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_frames scripts.testes.test_temporal_agregacao scripts.analise.test_avaliacao_individuos -q`.
Resultado:31 testes aprovados (8 leitor/inventário,10 núcleo,13 avaliador).
Verificados começo/meio/fim, k=1/3/4/5/7/9, pedido fora de ordem, cache sem
mutação, índice inexistente, hash/metadata divergentes, anotações inválidas,
duplicatas, partições e cobertura. Sem seleção de modelo ou alteração de métrica.

Próxima unidade: tarefa3, adaptador temporal da limiarização, mantendo o clássico
e o híbrido independentes e testando equivalência k=1. Tarefas3–10 pendentes.

## Registro anterior — tarefa1

Plano: analise/plano_implementacao_temporal_20261018.md.
Data: 18/10/2026. Etapa autorizada e concluída: tarefa1, núcleo temporal e testes
sintéticos. Implementação direta; nenhum treinamento, round ou vídeo real executado.

## Registro de execução

- Task 1: complete. Criados algoritmos/temporal/__init__.py e agregacao.py;
  testes em scripts/testes/test_temporal_agregacao.py.
- TDD: primeira execução falhou com ModuleNotFoundError para algoritmos.temporal,
  antes da implementação. Após implementação, nove testes passaram; a cobertura
  foi ampliada para dez testes, incluindo grade de métodos/k/alvos e determinismo.
- Ruling: manter checkout indicado pelo pesquisador, branch
  apenasavaliacao-deteccao, com alterações aditivas — os módulos atuais e planos
  incluem arquivos ainda não versionados; um checkout de HEAD não os reproduziria.
  Não criar worktree, mover pastas, sobrescrever alterações ou fazer commit.
- Ruling: limitar a entrega desta etapa ao núcleo e testes sintéticos, conforme
  escopo anunciado e aprovado. Tarefas2–10 não estão concluídas.
- Interfaces conferidas: window_indices fornece índices únicos; aggregate recebe
  arrays e índice local do alvo, não lê vídeo nem anotações; leitor da tarefa2
  deverá preservar os índices de origem. Não existe ainda integração aos detectores.

## Implementado

Janelas k=1,3,4,5,7,9 deslocadas nas bordas; média, mediana, extremo claro/escuro,
média/mediana após fluxo óptico com máscaras de confiabilidade; NLM temporal
em luminância para k ímpar. k=1 retorna cópia pixel a pixel idêntica ao alvo.
Parâmetros efetivos ficam no diagnóstico retornado. NLM registra a permutação
que coloca o alvo no centro da API sem repetir frames nas bordas.
Os algoritmos das três famílias permanecem independentes e intactos.

## Conferência

Comando: `.venv/Scripts/python.exe -m unittest scripts.testes.test_temporal_agregacao scripts.analise.test_avaliacao_individuos -v`.
Resultado: 23 testes aprovados, sendo10 do núcleo e13 do avaliador existente.
Verificados overflow, janela par, polaridade, entradas inválidas, identidade,
deslocamento sintético, fallback sem vizinho válido, bordas do NLM, permutação,
determinismo e ausência de mutação em toda a grade suportada.
A regressão do avaliador confirma localização agrupada0/2, classificação
separada, IoU inclusivo0,50, exclusividade e agregação de contagens.

Revisão independente somente leitura: sem achados materiais. Sugestões de
cobertura para mutação e aligned_median incorporadas aos testes.

## Limites e continuação

Isto valida comportamento de código, não melhora de F1. Nenhuma amostra real,
modelo ou dado original foi modificado. Não há novo PDF experimental: nenhum
round foi executado. O leitor de vídeos e a validação de índices/manifestos
(tarefa2) são a próxima unidade do plano; as demais integrações estão pendentes.
