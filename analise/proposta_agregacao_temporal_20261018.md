# Comparação temporal nos vídeos existentes — desenho para aprovação

Data: 18/10/2026. Desenho aprovado pelo pesquisador em 18/10/2026; nenhum novo treino ou round temporal executado.
Aplicam-se brainstorming e protocolo-tcc. Esta proposta não altera resultados históricos.

## Decisões do pesquisador

Usar vídeos já gravados da base, manter limiarização, blobs e watershed separados,
comparar o melhor clássico e o melhor híbrido de cada família, variar k e a forma
de combinar frames e disponibilizar imagens, vídeos e PDFs nos padrões existentes.
A prioridade volta a ser localizar indivíduos das classes originais 0 e 2 juntos.
Os detalhes abaixo foram aprovados como desenho; a autorização atual cobre preparar
o plano de implementação, não iniciar treinos ou rounds.

## Pergunta e critério principal

Juntar frames consecutivos melhora a localização de indivíduos no quadro de
referência, em comparação ao mesmo detector com k=1?

Métrica principal: F1 de indivíduos agrupados 0+2, calculado após somar TP, FP e FN.
Não é a média dos F1 das classes. Pareamento exclusivo, IoU >= 0,50, máxima
cardinalidade e depois maior soma de IoU, reutilizando o avaliador do projeto.
Uma previsão 2 sobre uma anotação 0 corretamente localizada conta como TP de
indivíduo, mas como erro na classificação. Duplicatas continuam sendo FP.
Classe 1 fica separada; nenhuma anotação é convertida, excluída ou corrigida.
Mostrar F1, precisão, recall e contagens por classe como diagnóstico.
Registrar também cobertura dos pequenos, trocas 0/2 e resultados por participante.

Comparações sempre usam os mesmos quadros, protocolo e partição. Priorizar maior
F1 agrupado; empate exato favorece k=1, depois menor k e ID estável. Não impor piso
de recall ou ganho mínimo arbitrário. Reportar diferenças pareadas e intervalos
por bootstrap de participantes, não de frames correlacionados. Um ganho pontual
sem evidência consistente será descrito como exploratório.

## Seis referências e dados

São seis linhas independentes: clássico e híbrido de cada uma das três famílias.
Não combinar caixas nem classificadores entre famílias.

Antes de congelar as referências, reavaliar caixas salvas dos finalistas da
seleção histórica com a métrica agrupada. Não escolher pelos vídeos finais.
Universo clássico: IDs dos respectivos `scripts/<familia>/videos/plano_final.json`:
limiarização s068/s067/s090/s099/s101; blobs s052/s082/s084/s103/s051;
watershed s063/s064/s061/s062/s098.
Universo híbrido: candidatos dos congelamentos de seleção dos batches
limiarização 20261005T203812339611Z, blobs 20261006T173239653966Z e
watershed 20261018T132347371907Z. Incluir o controle de cada congelamento.
O universo é finito: “melhor” significa melhor destes finalistas na seleção,
não melhor de todo experimento já feito. Registrar IDs completos, hashes,
modelos, previsões e participantes; nunca resolver colisão só pelo ID s000.
Ausência de caixas ou modelo impede congelar aquela referência; não substituir
silenciosamente por outro candidato nem reconstruir métricas a partir de F1.

Desenvolvimento: manifesto existente, 133 imagens, participantes
11,15,19,21,22,23,35,36,60. Painel externo histórico: 45 imagens, 12,30,47.
Seleção posterior: 60 imagens e vídeos 13,29,52,54 (5850 frames).
Vídeos finais: 14,24,38,82 (5910 frames).
Conferir estes inventários e a disponibilidade antes da execução.

As imagens exportadas estão espaçadas: os vizinhos devem vir dos MP4 originais,
não da próxima imagem anotada. Validar índice, resolução, orientação, FPS e
correspondência visual com o quadro anotado; nunca ajustar as anotações.
No experimento temporal, todas as condições, inclusive k=1, recebem o alvo
decodificado do mesmo MP4. Identidade k=1 refere-se a esse alvo. JPEG exportado
pode diferir por compressão: conferir a diferença no round0 e não exigir
igualdade pixel a pixel entre JPEG e MP4 nem atribuir essa diferença a k.
Normalização, mineração de negativos, seleção de parâmetros e treinamento ficam
apenas no treino de cada fold. Todos os frames e janelas de um participante ficam
no mesmo grupo. Nenhuma anotação vizinha entra como informação da inferência.
As partições têm exposição histórica: não apresentar nenhum desses conjuntos
como teste inédito. O uso anterior da seleção para escolher referências também
deve constar como limitação da comparação exploratória.

## Frames e métodos propostos

Valores de k: **1, 3, 4, 5, 7 e 9**, com passo temporal de um frame.
k=1 preserva exatamente a imagem de entrada e serve de controle.
Para alvo t, início da janela = t - floor((k-1)/2); usar k frames consecutivos.
Assim k=4 usa t-1,t,t+1,t+2. Nas bordas deslocar a janela inteira para dentro
do vídeo, mantendo o alvo e k frames únicos. Vídeo com menos de k frames é
incompatível, não permite repetição silenciosa ou exclusão de amostras.
O processamento é offline, portanto pode usar frames posteriores ao alvo.
Registrar duração real (k-1)/FPS; k igual não implica duração igual entre vídeos.

Comparações simples: média, mediana e máximo por pixel. Calcular sem overflow,
converter ao formato de entrada uma única vez. Máximo é hipótese para indivíduos
claros e pode criar rastros; se o detector congelado exigir indivíduos escuros,
usar mínimo como equivalente e registrar explicitamente a polaridade.
O alvo geométrico e sua anotação permanecem os mesmos em todos os casos.

Comparações com movimento: alinhar cada vizinho ao alvo por fluxo óptico denso,
depois média ou mediana. Proposta inicial: Farneback do OpenCV, sem GPU obrigatória.
Invalidar regiões fora da imagem, inconsistência ida/volta e falha fotométrica;
nessas regiões usar o alvo, sem fabricar informação. Fixar parâmetros e critérios
no plano executável antes de avaliar F1. A escolha dos valores iniciais fica ao
implementador, documentada; não otimizar no painel externo. Alinhamento global
da câmera, sozinho, não corrige movimentos diferentes entre espermatozoides.

Comparação adicional: Non-local Means temporal do OpenCV, apenas k=3,5,7,9;
a API exige janela ímpar. Não chamar k=5 de k=4. Usar o mesmo alvo e registrar
os parâmetros efetivos. VBM3D e outras técnicas avançadas ficam como extensão
posterior, não aumentam automaticamente este ciclo.

## Rounds propostos e orçamento

Proposta de nova linhagem temporal round0 a round5, sem renomear rounds antigos.
Cada família continua independente. As etapas dependem da análise anterior;
o orçamento é máximo, não obrigação de testar combinações sem justificativa.

| Round | Pergunta e execução proposta | Limite |
|---|---|---|
| round0 | Congelar referências, validar frames, k=1, métrica, janelas, inferência e geração de artefatos | Seis controles; smoke test de um quadro por participante de desenvolvimento |
| round1 | Média, mediana e máximo sem alinhamento, todos os k | 16 condições por linha; 96 no total |
| round2 | Alinhamento ajuda em relação ao alvo e à melhor combinação simples? | 10 alinhadas + k=1 + melhor simples por linha; até 72 |
| round3 | NLM temporal melhora os candidatos anteriores? | 4 NLM + k=1 + dois melhores anteriores por linha; até 42 |
| round4 | Retreinar o SVM no domínio temporal melhora em relação ao controle também retreinado? | Até três entradas por família híbrida: k=1 e duas temporais; até 300 ajustes de pipeline |
| round5 | Confirmar a shortlist com avaliação por participante e fechar decisões | Até três condições por linha; até 2000 ajustes de pipeline na confirmação híbrida |

Rounds1–3 avaliam 133 alvos por condição (até 12768, 9576 e 5586 inferências).
Os híbridos usam modelos congelados nessa triagem: isso mede transferência para
o novo domínio, não treinamento temporal otimizado nem generalização OOF.
Rotular essa triagem como desempenho aparente nos dados de desenvolvimento;
não misturar seus gráficos com resultados OOF como se fossem equivalentes.

No round4, treinar novamente k=1 e entradas temporais com protocolo idêntico.
O filtro de aceitação terá indivíduos 0/2 positivos, candidatos de fundo e
aglomerados como negativos conforme o pareamento de treino documentado.
Preservar o componente nativo de classificação 0/2 quando existir; nunca usar
classe anotada para converter previsão. Se a saída for binária indivíduos,
declarar que não distingue 0 de 2 e não inventar F1 de subclasses; reportar
“não aplicável” para esse componente. Não reutilizar um filtro treinado somente
para aceitar classe 0 como se já tivesse sido treinado para aceitar 0/2.
Manter extrator e família de kernel da referência; pesquisar C em 0,1/1/10 e
calibrar corte exclusivamente dentro do treino, com folds por participante.
Contabilizar separadamente ajustes de pipeline e de classificadores internos.
No round4, a grade cabe em 3 famílias x 3 entradas x 3 valores de C x 9 folds
= 243 ajustes, mais até nove reajustes completos. Cortes são obtidos de escores
OOF de treino, sem novos ajustes para cada corte; esta etapa permanece exploratória.
Usar LOGO nos nove participantes para gerar esses escores. Escolher corte e C
nesses mesmos escores é seleção exploratória: o F1 resultante não é estimativa
OOF independente da seleção do corte. Rotular essa distinção explicitamente.

No round5, usar LOGO externo nos nove participantes de desenvolvimento e LOGO
interno nos oito restantes para selecionar entrada, C e corte entre a shortlist.
O teto sem reaproveitamento de cache é 3 famílias x 9 folds externos x 8 internos
x 3 entradas x 3 valores de C = 1944 ajustes, mais 27 reajustes externos e até
nove completos, total 1980. O teto de 2000 não permite ampliar a grade.
Reajustar no treino externo e prever apenas o participante retido. Não executar
uma seleção extra sobre o participante externo.
O corte de cada fold externo é escolhido sobre os escores OOF dos oito grupos
internos, junto com entrada e C; depois fica fixo ao prever o nono grupo.
Caches devem distinguir treino, transformação, janela, parâmetros, versão e alvo.
A shortlist foi explorada
anteriormente nesses dados: a confirmação aninhada não remove esse histórico.
Nos clássicos, não há ajuste de SVM; selecionar parâmetros temporais somente
nos grupos internos e avaliar a escolha no grupo externo usando caixas salvas.
O painel externo histórico só é consultado depois de fechar a shortlist, sem
reabrir busca em reação ao seu resultado.

Para os modelos destinados ao painel, seleção e finais, usar somente os nove
participantes de desenvolvimento. Para cada entrada candidata, fixar C e corte
por LOGO nesses nove e reajustar uma vez com todos eles.
Reutilizar os escores LOGO do round4 para essa escolha, após conferir hashes
e identidade do pipeline; o orçamento não prevê repetir esses ajustes.
Painel externo, participantes de seleção e finais nunca entram no treino ou na calibração.
A seleção posterior pode escolher entre essas entradas/modelos já fixos,
mas não ajustar seus cortes, parâmetros ou pesos. No clássico, a mesma regra
vale para os parâmetros de agregação. Congelar os artefatos antes dos finais.

Após round5: selecionar entre até duas alternativas temporais por linha nas
imagens de seleção; produzir vídeos de seleção de k=1 e da alternativa escolhida
(até 12 condições, 48 MP4 e 70200 inferências). Congelar a escolha antes dos
vídeos finais; produzir os dois contrastes também nos finais (até 48 MP4 e
70920 inferências). Não promover uma alternativa pior para justificar o ciclo.
Registrar tempo e armazenamento no piloto; se o orçamento se mostrar inviável,
apresentar redução de escopo antes de executar, sem eliminar casos em silêncio.

## Implementação futura, artefatos e verificação

Preservar as entradas públicas dos detectores. Utilitário temporal compartilhado
em algoritmos/; integração dos híbridos em algoritmos/hibridos/ e dos clássicos
em sua localização existente. Executores e testes em scripts/, relatórios em
scripts/analise/, modelos em algoritmos/hibridos/modelos/<familia>/temporal/.
Resultados propostos: resultados/frame-to-frame/<familia>_temporal/roundN/batch__...,
e <familia>_hibrido_temporal para os híbridos. Vídeos sob resultados/videos/ com
a mesma identidade, fases selecao/final. Estes destinos só serão materializados
após aprovação; nenhuma pasta ou resultado antigo será movido.

Cada round terá plano, execução, configuração completa, hashes, caixas salvas,
contagens, análise, galeria e PDF gerado por código. PDF: gráfico F1 agrupado
versus k por método, comparação com k=1, precisão/recall, F1 por classe quando
aplicável, participantes, pequenos, FP/FN, tempo e limitações. Distinguir triagem,
OOF, avaliação aninhada e painel externo. Renderizar e inspecionar todas as páginas.
Imagens: anotação à esquerda e detecção à direita, cores por classe, navegação
por configuração/vídeo/quadro; quadro combinado como diagnóstico adicional.
Vídeos devem mostrar detecções sobre o quadro original e ser reproduzíveis em
MP4, com índice navegável e metadados; não entregar apenas JSON ou imagem fundida.

Testes necessários: identidade k=1, média/mediana inclusive k par, polaridade,
movimento sintético, oclusão e bordas, geometria/escala, frames vazios, duplicatas,
trocas 0/2, isolamento de participantes, cache e determinismo. A avaliação
agrupada reutilizará scripts/analise/avaliacao_individuos.py, conferida contra
exemplos manuais. Regenerar relatório/galeria não pode disparar treinamento.

## Pesquisa e limites da hipótese

- OpenCV, denoising multi-frame: https://docs.opencv.org/4.x/d1/d79/group__photo__denoise.html
- Buades e Lisani, Video Denoising with Optical Flow Estimation (2018): https://www.ipol.im/pub/art/2018/224/
- Ehret e Arias, Implementation of VBM3D and Some Variants (2021): https://www.ipol.im/pub/art/2021/340/

São bases técnicas para testar redução de ruído temporal e compensação de
movimento, não evidência de aumento de F1 nesta base. Média pode apagar pequenos
indivíduos em movimento; máximo pode aumentar FP; fluxo pode falhar em textura
fraca e oclusões. O experimento existe justamente para medir esses efeitos.
Mudanças adicionais nos detectores (propostas multiescala, atributos temporais,
mineração de negativos, novos classificadores) serão outro contraste explícito,
posterior ao teste de agregação; não atribuir seu eventual ganho somente a k.

## Entrega desta etapa

Desenho escrito e registro da métrica atual. Implementação, novos treinamentos,
rounds, PDFs e vídeos temporais ainda pendentes de aprovação e execução.
