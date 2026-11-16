# Round0 — inspeção da limiarização híbrida com SVM

Data: 03/10/2026.

**Estado atualizado: round0 executado; SVM h02 treinada e avaliada em 45
quadros de validação. Treino h01 inviável pela cobertura. Resultados com
limitações, sem aprovação de desempenho ou configuração vencedora.**
As seções iniciais preservam o planejamento original; a seção final registra
a execução aprovada e prevalece sobre referências anteriores a pendências.
O fechamento abaixo registra a autorização ampliada e os resultados finais.

## 1. Finalidade e vínculo com o histórico

Manter o sistema de rounds: inspeção inicial, revisão conjunta, planejamento
da rodada seguinte, execução pelo pesquisador e análise dos resultados.
Segundo o [protocolo vigente](protocolo_rodadas.md), round0 fica fora da contagem
dos rounds de desenvolvimento. As cinco rodadas do detector antigo não
determinam automaticamente quantas rodadas terá o híbrido.

O objetivo é conferir máscaras, caixas, características, rótulos de treino e
saídas de avaliação antes de pesquisar desempenho. Não há F1 mínimo para
aprovar a inspeção, ranking de finalistas ou escolha automática de vencedores.
Uma execução correta com desempenho baixo pode orientar o round1; vazamento,
rotulagem inválida ou incompatibilidade das saídas impedem avançar.

O [desenho híbrido aprovado](limiarizacao_svm.md) usa segmentação clássica para
gerar candidatos e SVM RBF para classificá-los em 0, 1 e 2. A regra de área
permanece como controle. O código já disponível não inclui um executor de
rounds do híbrido, painel comparativo
ou PDF do round0. Essas integrações são trabalho posterior a este plano.

## 2. Round0-A: inspeção da segmentação

Propor reutilizar os seis quadros do
[round0 de blobs](../scripts/blobs/inspecao/round0.json), todos pertencentes
ao conjunto histórico de desenvolvimento. Foram escolhidos anteriormente
pela composição das anotações, sem observar resultados do híbrido.

| Vídeo | Quadro | Normais | Aglomerados | Pequenos | Inspeção |
|---|---:|---:|---:|---:|---|
| 11 | 0 | 43 | 0 | 0 | Referência inicial da limiarização |
| 12 | 200 | 29 | 1 | 3 | Três classes presentes |
| 19 | 0 | 19 | 4 | 0 | Aglomerados e bordas |
| 21 | 0 | 21 | 0 | 3 | Pequenos em outro vídeo |
| 23 | 0 | 4 | 0 | 0 | Cena pouco povoada |
| 36 | 1300 | 44 | 0 | 1 | Cena densa e bordas |

As contagens foram transcritas do registro histórico, **não recontadas nas
anotações originais nesta preparação**. A futura pré-conferência deve reler
os TXT e conferir os hashes de JPEG/TXT contra o plano de procedência.
Ausência ou divergência interrompe a preparação; não equivale a quadro vazio.

### Configurações propostas

Usar como controle os parâmetros de `c01` do
[round1 histórico da limiarização](../scripts/limiarizacao/rodadas/round1.json),
que repetem a referência inicial. Não selecionar o controle pelo desempenho
nos vídeos finais. Parâmetros comuns propostos:

- Polaridade clara, conectividade 8, área mínima 1 e sem área máxima.
- Abertura e fechamento desligados: elipse 3×3, zero iterações.
- Regra de área: pequeno até 40 pixels; aglomerado a partir de 150 pixels.
- Vizinhança do contraste local: raio 3 pixels na variante aprimorada.

| ID proposto | Implementação | Limiar | Suavização | Correção de fundo | Objetivo |
|---|---|---|---|---|---|
| h00 | Detector histórico | Otsu | Desligada | Desligada | Referência |
| h01 | Variante aprimorada, classe por área | Otsu (`method=base`) | Desligada | Desligada | Conferir equivalência com h00 |
| h02 | Variante aprimorada, classe por área | Adaptativo gaussiano, janela 31, offset −3 | Desligada | Desligada | Inspecionar o limiar local |
| h03 | Variante aprimorada, classe por área | Igual a h02 | Gaussiana 3×3 | Desligada | Isolar o efeito da suavização |
| h04 | Variante aprimorada, classe por área | Igual a h02 | Desligada | Top-hat elíptico 31×31 | Isolar o efeito da correção de fundo |

Total proposto: **6 imagens × 5 caminhos = 30 avaliações de imagem**.
Não combinar suavização e correção de fundo nesta sondagem, para facilitar
o diagnóstico de cada efeito. Os parâmetros são hipóteses iniciais, não valores
ótimos. h00/h01 verificam equivalência, não representam duas candidatas distintas.
O campo `base.metodo=otsu` não é aplicado quando `method=adaptive_gaussian`.

Conferir por imagem:

1. Imagem original, imagem processada e máscaras antes/depois da morfologia.
2. Correspondência de caixas e classes de h00/h01; tempos e identificadores
   de algoritmo podem diferir, mas a detecção deve ser equivalente.
3. Componentes aceitos/descartados e sete características finitas: área,
   alongamento, ocupação, intensidade média/desvio, circularidade e contraste.
4. Perdas de pequenos, união de objetos, fragmentação, ruído e comportamento
   nas bordas. Distinguir ausência na máscara, filtro de área e erro de caixa.
5. Pares geométricos de treino: inequívocos, ambíguos e sem correspondência;
   contagem por classe e vídeo. Esta conferência não ajusta a SVM.
6. Avaliação histórica e visualização das anotações e detecções lado a lado.

## 3. Round0-B: piloto supervisionado condicionado à cobertura

Os seis quadros de inspeção não serão divididos aleatoriamente em objetos de
treino e validação. No recorte histórico, aglomerados estão em somente dois
vídeos; isso não sustenta presumir uma divisão externa e folds internos com
as três classes. Mesmo uma anotação presente pode não gerar candidato pareável.

Propor como universo de preparação os **178 quadros históricos de desenvolvimento**,
dos vídeos 11, 12, 15, 19, 21, 22, 23, 30, 35, 36, 47 e 60. São os quadros
0, 100, ..., 1400, excluindo 900 e 1100 do vídeo 23 por ausência de anotação.
Esse universo é uma referência para conferir cobertura, não uma autorização
para usar todas as imagens como treino ou uma partição já selecionada.

Antes de fechar o manifesto supervisionado:

1. Verificar a identidade de doador/indivíduo por vídeo nos metadados disponíveis.
   Quando não for possível estabelecer esse vínculo, registrar a limitação e
   acordar explicitamente o agrupamento apenas por vídeo.
2. Conferir a quantidade de anotações e de pares inequívocos das três classes
   por grupo. Essa conferência de candidatos requer execução futura da
   segmentação, mas não treino. Nenhuma contagem desse tipo foi obtida aqui.
3. Fixar uma divisão de desenvolvimento em treino e validação separada dos
   folds internos de treino (nome `validation` no manifesto). Um grupo inteiro deve
   pertencer a uma só partição. Os seis quadros de inspeção mantêm a partição
   de seus respectivos grupos, sem serem forçados todos ao treino.
4. Excluir desta sondagem os vídeos históricos de seleção 13, 29, 52, 54 e
   finais 14, 24, 38, 82. Seus resultados já conhecidos continuam documentados;
   não serão apresentados como dados inéditos.
5. Gerar manifesto com caminhos, IDs, quadros, grupos, partições e nota de
   exposição; congelar também hashes das entradas, código e configurações.

Para o piloto, propor **C=1, gamma=0,1, seed=42 e dois folds agrupados**.
A grade tem uma única combinação: confere o fluxo, não pesquisa hiperparâmetros.
Esses valores e a divisão dependem de revisão antes do congelamento.
Cada fold deve conter as três classes nos dois lados, conforme a exigência
atual do código. Não relaxar essa exigência, duplicar amostras ou mudar folds
automaticamente caso faltem classes. Documentar a falta de cobertura e revisar.

Depois de confirmar os dados, propor um modelo para h01 e outro para h02,
treinados somente na partição train, cada qual com suas próprias características
e candidatos. h03/h04 ficam como diagnóstico de segmentação nesta primeira etapa.
Se h01 ou h02 não fornecer cobertura suficiente, registrar a limitação e
não produzir um modelo fictício nem escolher outra configuração silenciosamente.

Em cada comparação externa ao treino: h00 histórico; segmentação correspondente
com área; mesma segmentação com a SVM correspondente. h00 deve produzir as mesmas
detecções nos dois relatórios; sua repetição não é nova amostra independente.
O número total de imagens processadas/ajustes será registrado após a divisão,
sem presumir neste documento um tamanho de treino/validação ainda desconhecido.

## 4. Medição, rótulos e revisão

Manter a avaliação vigente: IoU >= 0,50, pareamento um para um por grupo
indivíduos (0/2) ou aglomerados (1), maximizando quantidade de pares e depois
soma das IoUs. Somar TP/FP/FN antes de calcular taxas. Informar precisão,
recall e F1 de indivíduos/aglomerados, cobertura das classes e erros 0/2,
além do diagnóstico estrito por classe e dos resultados separados por vídeo.
Casos indefinidos permanecem null. Não fazer ranking de round0 ou impor
desempate automático. As definições dos avaliadores não serão modificadas.

Para os **rótulos de treino**, usar a regra já aprovada do híbrido: IoU >= 0,50,
par viável único nos dois lados, ignorando a classe estimada pelo detector.
Essa regra conservadora é diferente do matching ótimo de avaliação. Registrar
as exclusões; macro-F1 da validação cruzada nos pares não mede cobertura dos
objetos ausentes nem desempenho completo de detecção. Sem classe de fundo,
a SVM atribui 0/1/2 a todo candidato aceito; não é um filtro aprendido de ruído.

Aprovar a saída do round0 após revisão conjunta quando houver:

- Integridade de entradas e originais preservada; grupos/partições conferidos.
- Equivalência h00/h01 e conversão correta das caixas para avaliação/exportação.
- Máscaras, características e rótulos de treino inspecionados e sem falha técnica.
- Se realizado o piloto: Pipeline ajustado só no treino, folds válidos,
  modelo identificado e incompatibilidade de configuração recusada na inferência.
- Saídas completas e rastreáveis, com erros/desempenho insuficiente documentados.

Se só o round0-A puder ser concluído, registrar **inspeção de segmentação
concluída; piloto SVM pendente**. Isso não equivale a validar o híbrido completo.
Os rounds de otimização dependem da revisão; não há avanço automático.

## 5. Entregas necessárias para executar

Preparar posteriormente um executor próprio do round0, preservando os scripts
históricos. O executor deve oferecer conferência sem treino, lotes de inspeção
sem SVM, execução supervisionada explícita e resumo por configuração/vídeo.
Não se deve usar `train` como substituto da conferência: hoje ele extrai
rótulos e já inicia o ajuste quando os dados são válidos.

O código atual `hibrido.py inspect` inspeciona uma imagem sem anotações;
`compare` exige modelo treinado. Portanto, o round0-A anotado requer integração
adicional e não está disponível apenas por escolher uma pasta chamada round0.

Saída proposta: `resultados/frame-to-frame/limiarizacao_svm/round0/` com
subpasta nova por execução. O congelamento deverá incluir plano, manifesto,
configurações, código/hashes e dependências. A execução deverá registrar
contagens, tempos, modelos aplicáveis, máscaras, candidatos, anotações,
detecções, pares/pendentes, comparações visuais e relatório da inspeção.
PDF e nomes definitivos dos arquivos dependem dessa integração; não são saídas
que o CLI atual já produza integralmente.

## 6. Preparação realizada nesta etapa

Conferidos por leitura: protocolo de rodadas, plano de desenvolvimento antigo,
seis entradas do round0 de blobs, parâmetros c01 históricos, documentação e
interfaces do híbrido. Não foram reexecutados testes, detectores, classificadores
ou métricas, nem lidas/recontadas as anotações originais. Os 127 testes citados
na entrega anterior são uma verificação anterior, não validação deste experimento.

Pendências antes da execução: aprovação das sondagens propostas; conferência
de grupos/cobertura; divisão e parâmetros congelados; integração do executor;
testes sintéticos da integração e conferência dos arquivos reais. Este plano
não substitui essas etapas nem autoriza treinamento automaticamente.
# Preparação do piloto supervisionado — proposta de 03/10/2026

Esta adição não congela uma partição nem autoriza execução. Usa as contagens
do inventário `inventario_base_svm_20261003.json`, preservando a amostra
histórica de 178 quadros e suas lacunas documentadas.

| Partição proposta | Vídeos | Quadros | Normais | Aglomerados | Pequenos |
|---|---|---:|---:|---:|---:|
| Treino | 11, 15, 19, 21, 22, 23, 35, 36, 60 | 133 | 2872 | 94 | 93 |
| Validação | 12, 30, 47 | 45 | 592 | 15 | 41 |
| Total | 12 vídeos de desenvolvimento | 178 | 3464 | 109 | 134 |

Justificativa: manter três dos quatro vídeos com aglomerados no treino
(11, 15, 19) e um na validação (12), com as três classes em ambas as partições.
Os vídeos 30 e 47 acrescentam à validação casos sem aglomerados. É uma
proposta baseada na cobertura anotada, não em desempenho do detector.
Não garante representatividade. A conferência posterior da documentação
oficial e do `videos.csv` local encontrou um participante distinto para cada
um dos 20 vídeos anotados. Neste conjunto, o ID do participante coincide com
o prefixo do vídeo. Usar esse ID publicado como `group_id`; a divisão proposta
não compartilha participantes identificados entre treino e validação.
Evidência e limites estão registrados em `inventario_base_svm_20261003.md`.

As contagens são ocorrências anotadas, não indivíduos únicos nem pares
efetivamente utilizáveis pela SVM. A segmentação e o pareamento podem eliminar
classes em alguns grupos. A extração deve ser conferida antes de decidir os
folds; o treino recusa folds sem cobertura das três classes nos dois lados.
Manter dois folds como proposta inicial, sujeita a essa conferência.

O código agora oferece `extract` e `train --cache`, documentados em
`limiarizacao_svm.md`. A próxima execução proposta é extrair características
somente dos quadros de treino, uma vez por configuração aprovada, e conferir
`matched_by_group_class` antes de treinar. Nenhuma extração real foi executada
nesta preparação. Os seis quadros de inspeção do round0 permanecem separados
em finalidade: não constituem estimativa independente de desempenho.

Os conjuntos históricos de seleção e final não entram neste piloto. Sua
exposição anterior continua registrada; não devem ser descritos como inéditos.

## Extração aprovada e executada em 03/10/2026

Autorização: preparar o manifesto definitivo e extrair características de
133 quadros de treino em h01/h02, conferindo cobertura antes de treinar.
Manifesto, configurações e procedência estão em
`scripts/limiarizacao/svm/`. Foram preservados 45 quadros de
validação no manifesto, sem segmentá-los. Cada participante fica em uma só
partição. As 356 entradas JPEG/TXT tiveram hashes conferidos contra o plano
histórico antes da extração e novamente depois, sem divergência.

Saídas em `resultados/frame-to-frame/limiarizacao_svm/round0/`:
`h01/`, `h02/` e `coverage_audit.json`. Cada extração contém 133 registros
de quadros, matriz bruta, rótulos/associações, hashes e registro de execução
concluída. A auditoria conferiu hashes das saídas e compatibilidade dos caches.
O script `check_extraction.py` na pasta do manifesto registra as verificações;
ele não ajusta estimadores e recusa sobrescrever o relatório existente.

| Configuração | Normais pareados | Aglomerados pareados | Pequenos pareados | Sem par | Ambíguos |
|---|---:|---:|---:|---:|---:|
| h01 — Otsu | 1412 | 48 | 7 | 18604 | 11 |
| h02 — adaptativo | 759 | 66 | 17 | 476646 | 28 |

Denominadores anotados no treino: 2872 normais, 94 aglomerados e 93 pequenos.
As contagens acima são pares conservadores para rotulagem, não métricas do
avaliador histórico. Candidatos sem par não equivalem automaticamente a falsos
positivos: podem incluir fragmentações, caixas com IoU insuficiente e objetos
sem anotação. A causa demanda inspeção visual, não foi determinada nesta etapa.

Conferência dos dois folds propostos, com seed 42, usando apenas o splitter
StratifiedGroupKFold (sem scaler, SVC ou busca de hiperparâmetros):

- h01: inválidos. Os sete pequenos pertencem exclusivamente ao participante 35,
  inviabilizando a presença da classe nos dois lados de qualquer divisão por
  participante. A divisão proposta também concentrou os aglomerados num lado.
- h02: válidos quanto à presença de classes. Um lado tem 485/44/13 pares
  (classes 0/1/2), grupos 15,19,21,22,35,60; o outro tem 274/22/4,
  grupos 11,23,36. O segundo fold inverte os lados. Poucos pequenos continuam
  limitando a estabilidade de qualquer estimativa futura.

Não foi treinado modelo nem calculado desempenho externo. A extração não
conclui a inspeção visual do round0, não escolhe h02 como vencedora e não
autoriza alterar configuração, pareamento ou divisão para obter resultados.
Recomendação de próxima etapa: inspeção visual das perdas de pequenos em h01
e da abundância de candidatos sem par em h02, usando somente o treino, antes
de decidir ajustes de segmentação ou treinamento do piloto.

## Fechamento do round0 e treinamento autorizado

O pesquisador autorizou continuar até concluir treinamentos e round0, sem
novas confirmações intermediárias. Executado o piloto h02 com C=1, gamma=0,1,
seed=42 e dois folds agrupados, sem busca adicional. Foram usados 842 pares
dos 133 quadros de treino. Macro-F1 interno: 0,749188747977389, condicional
aos pares utilizáveis; não mede desempenho completo do detector.

h01 não recebeu modelo: seus sete pequenos vêm de um único participante.
Nenhuma duplicação, troca de participantes ou relaxamento dos folds foi feita
para forçar o treino. h03 e h04 permaneceram sondagens de segmentação.

Executadas 36 avaliações diagnósticas: seis quadros × h00/h01/h02/h03/h04 e
h02+SVM. h00 e h01 produziram detecções idênticas nos seis quadros; todas as
características foram finitas. Máscaras, caixas, anotações, associações, métricas
e comparações PNG foram salvas. Painéis representativos dos seis quadros foram
inspecionados visualmente. Em 12/200, h01 perde objetos escuros/pequenos; em
19/0 e 21/0, h02 fragmenta o fundo; em 19/0, h03 reduz essa fragmentação,
sem eliminá-la. h04 em 11/0 mantém abundância de componentes. Em 36/1300,
a SVM classifica os componentes do fundo, sem rejeitá-los. Essas observações
não constituem auditoria individual de todas as caixas.

Validação externa ao treino: 45 quadros, participantes 12,30,47, sem ajuste
de parâmetros após consultar os resultados. O quadro 12/200 também aparece
no diagnóstico histórico do round0; a exposição é explícita.

| Caminho | F1 indivíduos | F1 aglomerados |
|---|---:|---:|
| Otsu histórico | 0,049943 | 0,000000 |
| Adaptativo + área | 0,000550 | 0,022472 |
| Adaptativo + SVM | 0,002604 | 0,206349 |

A SVM melhorou a classificação dos candidatos, especialmente aglomerados,
mas não resolveu o excesso de propostas: 127459 FP de indivíduos na validação.
O desenho atual não aprende rejeição de fundo. O round0 foi executado e seu
diagnóstico concluído, mas o híbrido não está aprovado como detector eficaz.
Os resultados indicam priorizar qualidade das propostas antes de ampliar
treinamentos. Não foi iniciado round1 nem consultado o conjunto histórico final.

Entregas em `resultados/frame-to-frame/limiarizacao_svm/round0/`:
`train_h02/model/`, `validation_h02/`, `round0/`, `conclusion.json` e
`index.html` (relatório navegável com 36 comparações). Scripts experimentais
em `scripts/limiarizacao/svm/`. O executor registra seu hash
e as configurações antes da execução; o fechamento registra hashes das saídas.
Não foi gerado PDF; as comparações estão disponíveis em PNG e HTML.

Conferência final: 57 testes de pipeline/algoritmo/avaliadores aprovados;
356 hashes dos originais intactos; hashes das saídas de treino, validação e
round0 conferidos; 133 quadros de treino e 45 de validação sem participante
compartilhado. O código histórico e os parâmetros congelados foram preservados.

## Continuidade autorizada — round1

Executadas três hipóteses fixadas antes da rodada: gaussiana 3×3 com área
mínima 1, 6 e 24 pixels, mantendo limiar adaptativo, demais parâmetros,
partições e SVM C=1/gamma=0,1/seed=42/dois folds. O filtro foi motivado apenas
pelos dados de treino: em h02, 336761 candidatos sem rótulo utilizável tinham
área menor que 6, enquanto os menores pares de normal/pequeno tinham 48/94.
Não se criou classe de fundo, novo matching ou filtro de forma nesta rodada.

As três extrações preservaram os mesmos 926 pares: 845 normais, 58
aglomerados e 23 pequenos. Os três modelos foram treinados; macro-F1 interno
0,776306, idêntico porque o filtro não alterou os exemplos pareados. Isso
não representa três ganhos independentes de classificação.

| Variante | Sem par no treino | FP indivíduos na validação | F1 indivíduos | F1 aglomerados |
|---|---:|---:|---:|---:|
| Round0 h02 | 476646 | 127459 | 0,002604 | 0,206349 |
| Gaussiana 3, área 1 | 199338 | 43218 | 0,007950 | 0,153846 |
| Gaussiana 3, área 6 | 96085 | 15826 | 0,021041 | 0,153846 |
| Gaussiana 3, área 24 | 30529 | 4563 | 0,065165 | 0,153846 |

Os resultados são dos mesmos 45 quadros de validação de desenvolvimento,
já expostos no round0. Cada variante localizou 175 indivíduos e 9 aglomerados
pela avaliação vigente. Não houve mudança de configuração após observar a
validação. O baseline repetido foi idêntico ao round0. Área 24 é promissora
para reduzir propostas, mas não foi declarada vencedora: o desempenho de
aglomerados caiu e o número absoluto de falsas detecções continua alto.

No painel do treino 21/0, os candidatos caem de 1523 para 666 e 253,
respectivamente; ainda existem caixas sobre o fundo. A próxima investigação
deve distinguir caixas inadequadas e fundo residual usando o treino, sem
converter automaticamente candidatos não pareados em negativos.

Entregas em `resultados/frame-to-frame/limiarizacao_svm/round1/`:
plano congelado, três configurações, caches, três modelos, avaliações por
quadro/vídeo, painel de treino, auditoria e `index.html`. Scripts experimentais:
`run_round1.py` e `report_round1.py` junto ao manifesto do piloto.
Verificados: 356 hashes dos originais, hashes das saídas, separação de
participantes e 57 testes. Nenhum dado histórico final foi processado.

Na consolidação ocorreu uma leitura com codificação padrão do Windows que
corrompeu acentos de descrições, sem alterar contagens. Os relatórios originais
de cada execução estavam corretos. A leitura foi corrigida para UTF-8; a
auditoria e o HTML usam esses originais. O snapshot inicial foi preservado
para manter seus hashes; `report_utf8.json` contém a consolidação corrigida.

## Round2 — offsets mais exigentes

Concluídas extração, treinamento e validação de offsets -5 e -7, mantendo
gaussiana 3×3, área mínima 24, janela 31, partições e parâmetros da SVM.
Hipóteses registradas antes da execução, motivadas pelo baixo contraste
dos candidatos residuais no treino. Não houve acesso ao conjunto final.

| Offset | Pares normais/aglomerados/pequenos | Sem par no treino | F1 indivíduos | F1 aglomerados |
|---|---|---:|---:|---:|
| -5 | 955 / 48 / 42 | 17524 | 0,125841 | 0,037037 |
| -7 | 967 / 35 / 46 | 12219 | 0,181676 | 0,000000 |

Ambos os modelos foram treinados com folds válidos. No offset -7, os FP de
indivíduos caíram para 1689, mas nenhum dos 15 aglomerados de validação foi
localizado no grupo correto. Portanto, o ganho em indivíduos não justifica
declarar essa configuração melhor de maneira geral. Avaliar separadamente
fragmentação/caixas e classificação de aglomerados antes de prosseguir.
O painel de treino 21/0 mostra redução de 253 para 141 e 88 candidatos,
com offsets -3/-5/-7, sem demonstrar por si só qualidade de classificação.

Resultados, dois modelos, plano e auditoria em
`resultados/frame-to-frame/limiarizacao_svm/round2/`; relatório em
`index.html`. Conferidos hashes de todas as saídas e 356 hashes dos originais,
baseline idêntico e separação de participantes. O núcleo do algoritmo e os
avaliadores não foram alterados; não houve nova execução de testes nesta rodada.

## Organização e round3

Atendendo ao padrão solicitado, os resultados agora estão exclusivamente em
`round0`, `round1`, `round2`, `round3`, sem sufixo de data. A inspeção visual do
piloto está em `round0/inspecao/`; scripts compartilhados em
`scripts/limiarizacao/svm/`. Migração registrada em `organizacao.json`, com
cópias dos scripts anteriores. Foram conferidos 5211 hashes das saídas
históricas após a mudança. O núcleo do híbrido não foi movido nesta etapa.

Diagnóstico no treino: os pares de aglomerados caíram de 58 para 48 e 35
com offsets -3/-5/-7; todos os pares restantes foram classificados como
aglomerados pelos modelos no próprio treino. Isso é diagnóstico in-sample,
não evidência de generalização. Motivou duas hipóteses de fechamento elíptico
3×3 e 5×5, uma iteração, mantendo offset -5, gaussiana 3, área mínima 24 e
parâmetros/divisão da SVM. Plano congelado antes de executar o round3.

Fechamento 3×3: 1074 pares, incluindo 57 aglomerados e 40 pequenos. O splitter
fixo gerou fold sem as três classes e o treino foi recusado. Não significa
impossibilidade de qualquer divisão agrupada: não se pesquisou outra seed
nem se alterou a regra para contornar o bloqueio.

Fechamento 5×5: 1060 pares (962 normais, 71 aglomerados e 27 pequenos),
15743 candidatos sem par e 4 ambíguos. Modelo treinado com macro-F1 interno
0,841392. Nos mesmos 45 quadros de validação de desenvolvimento:

| Variante | F1 indivíduos | F1 aglomerados | TP aglomerados | FP aglomerados |
|---|---:|---:|---:|---:|
| Offset -5, sem fechamento (round2) | 0,125841 | 0,037037 | 1 | 38 |
| Offset -5, fechamento 5×5 (round3) | 0,120503 | 0,480000 | 12 | 23 |

Recuperou aglomerados com pequena queda no F1 de indivíduos. Ainda há 2580
FP de indivíduos; não é aprovação geral do detector. Os pequenos pareados
no treino caíram de 42 para 27, indicando uma troca que merece inspeção.
Não foi consultado o conjunto final nem selecionado vencedor automaticamente.
Plano, saídas, modelo, bloqueio do treino 3×3 e auditoria estão em `round3/`.
Conferidos hashes das saídas, os 356 hashes dos originais e separação por
participante. Nesta etapa não houve mudança no algoritmo nem nos avaliadores.

## Round4 — formas do fechamento e diagnóstico dos folds

Testados retângulo 3×3 e cruz 5×5, uma iteração; demais parâmetros mantidos:
offset -5, gaussiana 3×3, área mínima 24, janela 31, C=1, gamma=0,1,
dois folds, seed=42. As duas hipóteses foram registradas antes da extração.

| Forma | Pares normais | Pares aglomerados | Pares pequenos |
|---|---:|---:|---:|
| Elipse 5×5, referência round3 | 962 | 71 | 27 |
| Retângulo 3×3 | 994 | 62 | 34 |
| Cruz 5×5 | 1039 | 68 | 35 |

As duas variantes tiveram o treino recusado: o StratifiedGroupKFold com seed
42 agrupou 11,15,19,22,23 num lado e 21,35,36,60 no outro. Todos os pares de
aglomerados ficaram no primeiro lado, impedindo presença das três classes em
ambos os lados. Não houve modelo nem avaliação externa dessas variantes.
Isso é uma limitação da divisão gerada, não falta absoluta de dados nem
evidência de desempenho inferior. Os pares adicionais não demonstram melhora
da classificação. O diagnóstico está em `round4/fold_diagnostics.json`.

Painel de treino 19/0 inspecionado: 138 candidatos com elipse 5, 149 com
retângulo 3 e 146 com cruz 5. O fechamento modifica conexões e caixas; a
contagem isolada não comprova acerto. Plano, caches, bloqueios, relatório e
auditoria preservados em `round4/`. Hashes das saídas e 356 hashes dos
originais conferidos. Não houve mudança no núcleo, teste novo ou acesso ao
conjunto final.

Antes de novas tentativas, a próxima etapa recomendada é registrar uma
divisão interna explícita por participante, com as três classes nos dois
lados, e reutilizá-la em todas as configurações comparadas. Seed fixa não
garante grupos fixos quando as contagens dos candidatos mudam. Não procurar
seed pelo F1. Uma revisão desse protocolo deve ser versionada, com reavaliação
dos controles sob os mesmos folds; os resultados atuais permanecem preservados.

## Round5 — folds explícitos, 04/10/2026

Executada a revisão anunciada do protocolo interno: participantes 11,23,36
de um lado e 15,19,21,22,35,60 do outro, alternando os lados nos dois folds.
Essa separação já aparecia no piloto; não foi pesquisada por F1. Conferida
a presença de 0/1/2 nos dois lados das quatro configurações antes de treinar.
A divisão externa de 133 quadros de treino e 45 de validação permanece intacta.

Novo módulo `algoritmos/hibridos/svm_fixed_folds.py`, com rejeição de
participantes duplicados/ausentes e folds sem cobertura. StandardScaler fica
no Pipeline ajustado dentro de cada fold. C=1 e gamma=0,1 continuam fixos;
uma única combinação, sem busca. Os módulos históricos não foram alterados,
permitindo verificar e reutilizar caches, sem nova segmentação do treino.
O novo protocolo é `explicit_participants_v1`; a seed 42 fica apenas como
registro de continuidade, não é usada para sortear esses folds.

| Fechamento | Macro-F1 interno nos pares | F1 indivíduos externo | F1 aglomerados externo |
|---|---:|---:|---:|
| Elipse 3×3 | 0,703216 | 0,127347 | 0,114286 |
| Elipse 5×5 (controle) | 0,735717 | 0,120503 | 0,480000 |
| Retângulo 3×3 | 0,765478 | 0,120503 | 0,193548 |
| Cruz 5×5 | 0,777440 | 0,127709 | 0,163265 |

Quatro modelos treinados e avaliados. O controle reproduziu suas métricas
externas anteriores: com hiperparâmetros fixos e refit em todo o treino,
mudar os folds internos muda a estimativa CV, não o conjunto usado no ajuste
final. Não comparar o macro-F1 antigo e novo como melhora/piora do algoritmo.
A CV também é condicional a candidatos diferentes entre configurações.

A elipse 5×5 manteve maior F1 de aglomerados neste conjunto; nenhum critério
global de vencedor foi criado. As três alternativas permanecem com F1 de
indivíduos próximo de 0,12 e muitos FP. O próximo problema de pesquisa é
rejeição de propostas de fundo, com rotulagem explícita e auditável, sem
assumir que todo candidato sem pareamento seja um negativo.

Resultados e quatro modelos em `round5/`. PDF de dez páginas gerado
automaticamente e renderizado para conferência; HTML e índice atualizados.
Testes de folds, pipeline, relatórios e avaliadores passaram; hashes das
saídas e 356 hashes dos originais conferidos. O conjunto final não foi usado.

## Round5 — folds explícitos, 04/10/2026

Executada a revisão anunciada do protocolo interno: participantes 11,23,36
de um lado e 15,19,21,22,35,60 do outro, alternando os lados nos dois folds.
Essa separação já aparecia no piloto; não foi pesquisada por F1. Conferida
a presença de 0/1/2 nos dois lados das quatro configurações antes de treinar.
A divisão externa de 133 quadros de treino e 45 de validação permanece intacta.

Novo módulo `algoritmos/hibridos/svm_fixed_folds.py`, com rejeição de
participantes duplicados/ausentes e folds sem cobertura. StandardScaler fica
no Pipeline ajustado dentro de cada fold. C=1 e gamma=0,1 continuam fixos;
uma única combinação, sem busca. Os módulos históricos não foram alterados,
permitindo verificar e reutilizar caches, sem nova segmentação do treino.
O novo protocolo é `explicit_participants_v1`; a seed 42 fica apenas como
registro de continuidade, não é usada para sortear esses folds.

| Fechamento | Macro-F1 interno nos pares | F1 indivíduos externo | F1 aglomerados externo |
|---|---:|---:|---:|
| Elipse 3×3 | 0,703216 | 0,127347 | 0,114286 |
| Elipse 5×5 (controle) | 0,735717 | 0,120503 | 0,480000 |
| Retângulo 3×3 | 0,765478 | 0,120503 | 0,193548 |
| Cruz 5×5 | 0,777440 | 0,127709 | 0,163265 |

Quatro modelos treinados e avaliados. O controle reproduziu suas métricas
externas anteriores: com hiperparâmetros fixos e refit em todo o treino,
mudar os folds internos muda a estimativa CV, não o conjunto usado no ajuste
final. Não comparar o macro-F1 antigo e novo como melhora/piora do algoritmo.
A CV também é condicional a candidatos diferentes entre configurações.

A elipse 5×5 manteve maior F1 de aglomerados neste conjunto; nenhum critério
global de vencedor foi criado. As três alternativas permanecem com F1 de
indivíduos próximo de 0,12 e muitos FP. O próximo problema de pesquisa é
rejeição de propostas de fundo, com rotulagem explícita e auditável, sem
assumir que todo candidato sem pareamento seja um negativo.

Resultados e quatro modelos em `round5/`. PDF de dez páginas gerado
automaticamente e renderizado para conferência; HTML e índice atualizados.
Testes de folds, pipeline, relatórios e avaliadores passaram; hashes das
saídas e 356 hashes dos originais conferidos. O conjunto final não foi usado.

