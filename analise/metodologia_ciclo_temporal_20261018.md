# Metodologia do ciclo temporal

## Pergunta experimental

Combinar quadros vizinhos melhora a localização dos indivíduos, comparada ao
mesmo detector recebendo apenas o quadro original? A comparação mantém seis
linhas independentes: limiarização, Blobs e Watershed, cada uma nas versões
clássica e híbrida. Não há fusão das três famílias.

## O que significa juntar k frames

Para cada quadro que será avaliado, o algoritmo recebe uma janela de k quadros
do mesmo vídeo. As imagens são combinadas e o detector produz caixas para o
quadro alvo. A anotação usada na avaliação pertence somente ao quadro alvo.
As anotações não entram na combinação de imagens nem na inferência.

- Média: reduz variações de intensidade, mas pode borrar objetos móveis.
- Mediana: reduz alterações pontuais; também pode apagar objetos em movimento.
- Máximo para objetos claros: realça pontos brilhantes, com risco de rastros
  e falsos positivos.
- Média e mediana alinhadas: compensam movimento por fluxo óptico antes da
  combinação. O alinhamento passa por verificações de consistência; regiões
  inválidas recorrem ao quadro alvo.
- NLM temporal: reduz ruído usando semelhança entre pequenas regiões em
  quadros vizinhos. Tem custo computacional maior.

k=1 é o controle e reproduz o detector nativo com os mesmos parâmetros e
pesos de modelo. Foram considerados k=3, 4, 5,
7 e 9, respeitando as restrições de cada método; NLM usa janelas ímpares.
Para k=4, a janela interna é t-1, t, t+1, t+2. Nas extremidades do vídeo,
a janela é deslocada para conter quadros válidos distintos.

Este é um processamento de vídeos gravados, com acesso a quadros futuros.
Não demonstra funcionamento causal em tempo real. Também não é rastreamento:
um mesmo indivíduo pode aparecer e ser contado em muitos quadros.

## Dados e separação por participante

O desenvolvimento usa 133 quadros dos participantes 11, 15, 19, 21, 22, 23,
35, 36 e 60. O painel histórico tem 45 quadros dos participantes 12, 30 e 47.
A seleção usa 60 imagens e depois vídeos completos dos participantes 13, 29,
52 e 54. Os vídeos finais são dos participantes 14, 24, 38 e 82.

Os dados já foram vistos em experimentos históricos. A separação atual evita
mistura direta entre treino e avaliação, mas não transforma o painel final
em uma base inédita. Essa limitação acompanha os resultados.

Usar toda a base para treinar antes de comparar contaminaria a avaliação.
Por isso, os modelos destinados aos painéis usam todos os participantes de
treino previstos, preservando os participantes de seleção e finais fora do
ajuste do SVM. Nenhuma anotação original foi corrigida ou removida.

## Treinamento dos híbridos

Nos rounds0–3, os modelos de referência permanecem congelados; nesse estágio,
a conferência de k=1 verifica equivalência com o detector original. A partir
do round4, o SVM do controle k=1 também é reajustado pelo mesmo protocolo
agrupado aplicado às entradas temporais. Portanto, nos painéis posteriores,
k=1 significa entrada sem agregação com o modelo ajustado no desenvolvimento,
não identidade com os pesos históricos do híbrido. Os controles clássicos
continuam sem treinamento. Essa distinção impede atribuir ao processamento
temporal uma diferença causada apenas por trocar os pesos do controle.

Cada família mantém seu gerador de propostas. O SVM aceita ou rejeita essas
propostas; ele não cria uma caixa onde o gerador não encontrou um candidato.
Propostas positivas correspondem aos indivíduos originais das classes 0 e 2.
Aglomerados e fundo relativo às anotações fornecem negativos; casos ambíguos
são ignorados. Fundo anotado como negativo não garante ausência biológica de
um indivíduo não anotado.

O StandardScaler aprende a escala dos atributos apenas nas amostras de treino
do respectivo fold. Depois, um LinearSVC com pesos balanceados é ajustado.
Os candidatos de C são 0,1, 1 e 10. O corte de aceitação é escolhido a partir
dos escores de validação; esses escores são margens, não probabilidades.

No round4, cada participante fica de fora uma vez: é a validação LOGO
(leave-one-group-out). As previsões fora do treino são chamadas OOF. Escolher
C e corte e reportar o F1 sobre essas mesmas previsões ainda dá uma estimativa
aparente após seleção de parâmetros.

No round5 há uma camada adicional: o participante externo fica completamente
fora da escolha de entrada, C e corte. Nos oito participantes restantes,
uma validação interna escolhe esses parâmetros; o modelo então avalia o
participante externo. Esse processo é repetido para os nove participantes.
A shortlist foi construída com exploração anterior, portanto a estimativa
aninhada continua sendo exploratória.

O Blobs híbrido usado neste ciclo é binário: localiza indivíduos sem classificar
o subtipo 0/2. Limiarização e Watershed mantêm suas cabeças de classificação.
Não se apresenta um F1 de classificação de subtipos para a saída binária.

## Rodadas e decisão

| Etapa | Função |
|---|---|
| round0 | Piloto e conferência do controle k=1 |
| round1 | Média, mediana e máximo, variando k |
| round2 | Agregações com alinhamento |
| round3 | NLM e confronto com alternativas anteriores |
| round4 | Shortlist; ajuste dos SVMs e avaliação OOF |
| round5 | Seleção por participante externo, aninhada nos híbridos |
| Painel histórico | Diagnóstico de comportamento em participantes históricos |
| Imagens de seleção | Escolher uma alternativa temporal por linha |
| Vídeos de seleção | Comparar a alternativa com k=1 em todos os quadros |
| Congelamento | Fixar a escolha das seis linhas antes dos vídeos finais |
| Vídeos finais | Medir as escolhas fixadas e documentar ganhos ou perdas |

Não é obrigatório que o temporal vença. Se k=1 tiver melhor desempenho de
seleção, ele pode permanecer como escolha. A alternativa temporal também é
exportada para permitir comparação visual. Os vídeos finais não escolhem
novos parâmetros nem substituem retrospectivamente o vencedor congelado.

## Métrica principal e limitações

Indivíduos são as classes 0 e 2 agrupadas. O pareamento é exclusivo, com
IoU >= 0,50, priorizando a quantidade de pares e depois sua sobreposição.
Uma troca 0/2 com localização correta conta como acerto de localização e
erro de classificação. Aglomerados são relatados separadamente.

As contagens são somadas antes de calcular precisão, recall e F1. Os relatórios
também mostram resultados por participante, localização dos pequenos e erros
de classificação. O F1 agrupado pode ocultar desempenho ruim nos pequenos,
pois existem muito mais anotações normais.

Os intervalos apresentados usam bootstrap pareado por participante, não por
quadro. Isso respeita parcialmente a dependência entre quadros do mesmo vídeo,
mas há poucos participantes; os intervalos não corrigem a busca adaptativa de
configurações nem a exposição histórica aos dados.

## Artefatos verificáveis

Cada lote conserva plano, previsões, contagens, gráficos, PDF e imagens
comparativas. Nos vídeos há MP4 com anotações à esquerda e detecções à direita,
com FPS e quantidade de quadros conferidos por decodificação completa.
Modelos e versões têm hashes; as auditorias conferem separação dos grupos,
normalização, dimensões dos atributos e convergência do SVM.

Custos medidos durante execuções concorrentes não são benchmarks isolados de
desempenho. A validação de código não implica boa qualidade de detecção.
