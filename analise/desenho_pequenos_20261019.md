# Próximo ciclo: localização de indivíduos pequenos

Estado: desenho aprovado em 19/10/2026. Round0 concluído e auditado; demais
etapas pendentes. Orçamento e grades aprovados são hipóteses de teste, não resultados.

## Objetivo e decisões preservadas

Melhorar a localização de indivíduos 0+2, especialmente as perdas da classe 2,
sem fundir limiarização, Blobs e Watershed. Manter seis linhas independentes:
clássico e híbrido de cada família. O SVM continua próprio de cada híbrido.
O critério principal continua F1 = 2TP/(2TP+FP+FN), somando contagens, com
pareamento exclusivo IoU >= 0,50, máxima cardinalidade e depois máxima soma de IoU.
Troca 0/2 é TP de localização e erro de classificação; classe 1 é separada.
Não modificar, reclassificar ou excluir anotações para melhorar resultados.

Sucesso principal: superar o controle no F1 agrupado da seleção. Sucesso específico
nos pequenos: aumentar também a localização da classe 2, com denominadores e
variação por participante. São conclusões distintas: ganho agregado sem ganho nos
pequenos não resolve o objetivo deste ciclo. Não criar piso de recall, pesos na
métrica ou promoção automática de uma configuração perdedora em F1.

## Evidências e hipóteses

Fontes locais: conclusao_ciclo_temporal_20261018.json,
cobertura_propostas_controles_temporais.json e geometria_propostas_controles_temporais.json.

- Desenvolvimento: 133 quadros, 93 anotações pequenas. Cobertura não exclusiva
  dos pequenos: limiarização 33/93, Blobs 7/93, Watershed 9/93. Essas medidas são
  de propostas, não recall final, nem auditoria de cada referência clássica.
- No painel final anterior, Blobs híbrido selecionado teve F1 0,782017, mas apenas
  2/2936 ocorrências pequenas localizadas. As 2936 estão no participante 82.
- Geometria do controle de limiarização: entre falhas com centro dentro da caixa
  para classe 0, a razão mediana de áreas foi 2,4706. Isso não prova o mesmo erro
  para toda classe 2. Para uma caixa particular, IoU <= min(Ap,Ag)/max(Ap,Ag);
  razão >2 torna IoU >=0,5 impossível mesmo com centralização ideal.

H1: propostas em escalas menores ou máscaras locais recuperam pequenos ausentes.
H2: parte das propostas falha pela geometria; caixas mais justas podem melhorar
IoU, mas também perder indivíduos normais. H3: após melhorar propostas, a filtragem
SVM ou a supressão pode continuar removendo pequenos; medir cada etapa antes de
atribuir a causa ao treinamento. H4: o ganho espacial pode ou não sobreviver à
agregação temporal anteriormente selecionada.

Alternativas consideradas: só baixar o corte do SVM (não recupera propostas
ausentes e pode aumentar FP); buscar muitos valores de k (mistura causas e custo);
trocar por rede neural/ensemble (fora deste ciclo). Escolha proposta: correção
espacial por família, treino controlado e teste limitado da interação temporal.

## Dados e controles

Reutilizar os manifestos e hashes do ciclo anterior, sem ampliar a base:
desenvolvimento 11,15,19,21,22,23,35,36,60; diagnóstico histórico 12,30,47;
seleção 13,29,52,54; painel final histórico 14,24,38,82. Quadros adjacentes do
mesmo participante nunca atravessam folds. O painel histórico não escolhe perfis.

Todos esses conjuntos têm exposição prévia. Este novo ciclo é adaptativo após
analisar falhas anteriores: não é validação confirmatória independente. Não
inspecionar novas predições de seleção/final durante busca no desenvolvimento.
Não há novos participantes inéditos disponíveis no escopo; se forem fornecidos
posteriormente, exigem manifesto e plano prospectivo separados.

Cada linha terá dois tipos de controle explicitamente identificados:
1. referência legada congelada, proveniente do congelamento do ciclo temporal;
2. controle espacial k=1 com configuração legada, treinado sob o mesmo protocolo
   dos candidatos quando houver SVM. Não chamar esse reajuste de pesos históricos.

Registrar caminho, configuração, pesos, semântica de rótulos, versões e hashes.
Não escolher retrospectivamente NLM pelo F1 final anterior. Referências temporais
congeladas: limiarização clássica k1; híbrida mediana alinhada k7; Blobs clássico
mediana alinhada k9; híbrido máximo k3; ambos Watershed k1.

## Propostas por família (k=1 na exploração espacial)

Cada ramo adicional usa somente imagem e configuração. Mantém as propostas
legadas, acrescenta as do mesmo algoritmo e remove apenas duplicatas exatas
na fase de propostas. Não transplantar LoG para limiarização ou Watershed.
As seguintes grades são novas hipóteses, não parâmetros já validados:

| Família | Seis perfis adicionais de proposta |
|---|---|
| Limiarização | Otsu com área mínima 4; Otsu com área mínima 8; adaptativo Gaussiano janela 15 ou 31, C=-3, área mínima 4; top-hat branco elíptico 11 ou 21 seguido de Otsu, área mínima 4 |
| Blobs | LoG e DoG, cada um com resposta 0,02 ou 0,04, sigma 0,7–2,8; mais LoG e DoG com sigma 1–4 e resposta 0,02 |
| Watershed | Fatorial máscara Otsu ou adaptativa Gaussiana janela 31/C=-3, combinado com distância mínima entre marcadores 2, 4 ou 6 pixels |

Parâmetros dos ramos novos: objetos claros; escala espacial 1; sem abertura ou
fechamento inicial; área mínima 4 para Watershed; sem limite superior de área
adicional; caixas iniciais sem margem. Limiarização usa componentes conexos com
conectividade 8. Watershed usa transformação de distância euclidiana, picos
locais como marcadores, conectividade 8 e bacias limitadas pela máscara; não
gerar uma bacia sem marcador por fallback oculto. Blobs usa imagem normalizada
em [0,1], LoG com 5 sigmas lineares, DoG sigma_ratio=1,4 e overlap=0,5; raio
aproximado sqrt(2)*sigma convertido em caixa e recortado aos limites da imagem.
Preservar propostas nas bordas; explicitar clipping e caixas degeneradas.

Comparações de um fator: área 4 vs 8 no Otsu; janela 15 vs 31 no adaptativo;
top-hat 11 vs 21; resposta 0,02 vs 0,04 dentro do backend; intervalo de sigma
mantendo backend/resposta; máscara e distância em contrastes pareados no Watershed.
Otsu vs adaptativo é comparação de métodos completos, não efeito isolado de um pixel.

Não misturar scores incompatíveis entre ramos. No clássico, classificação segue
a política nativa de área, aplicada à geometria atual; registrar trocas para classe 1.
No híbrido, o SVM da família atribui uma margem comum às propostas. Limite operacional
de 2048 propostas/quadro por condição: excedê-lo invalida a condição com diagnóstico,
sem truncar caixas ou excluir quadros silenciosamente. Não é um limiar biológico.

## Geometria, treinamento e interação

Geometria: para até dois perfis espaciais por linha, comparar caixa intacta e
escalas centrais 0,75 e 0,90 de largura/altura, aplicadas após a geração e antes
da classificação/atributos. Mesmas imagens e propostas; nada usa caixas GT na
inferência. Recortar nas bordas; não afirmar que reduzir sempre melhora.
NMS e descritores permanecem fixos nesse contraste. Não introduzir ajuste de
limite IoU do avaliador nem regressor de caixas neste ciclo.

SVM: StandardScaler ajustado só no treino de cada fold; LinearSVC, C em
{0,1;1;10}, max_iter=20000, seed42. Preservar dimensão/ordem de atributos da
referência, cabeça de classificação quando existente e semântica binária do
Blobs. Labels positivos 0/2; negativos conforme política conservadora anterior;
ambíguos ignorados. Nenhuma mineração de negativos em seleção/final.

No round4 comparar a política de pesos original com multiplicador 2 apenas
nas propostas positivas associadas a GT classe 2 no treino. Usar rótulos e
associações da política de treinamento existente; cada proposta tem no máximo
um GT associado, escolhido por maior IoU e índice GT em empate. Registrar
quantidade de propostas por objeto/participante para revelar pseudorreplicação.
O multiplicador não altera scaler, avaliação nem a cabeça de subtipos; é argumento
sample_weight apenas do SVM binário, com class_weight balanced preservado.
Não duplicar imagens. Ausência de classe 2 no treino torna o contraste de pesos
idêntico; deduplicar e reportar suporte, sem buscar classe 2 em outro conjunto.
Fold sem as duas classes binárias é inviável: interromper e registrar, sem fabricar dados.

Corte escolhido por F1 agrupado em margens OOF internas, candidatos finitos
por quantis (até 101), zero e sentinelas do protocolo existente. Política de
desempate herdada para C/corte, registrada no manifesto; não ajustar no final.

Round4: fatorial até 2 propostas (legada/melhor espacial), 2 entradas (k1/temporal
legado congelado) e 2 pesos (1/2) nos híbridos. Deduplicar temporal=k1 e casos
sem classe 2. Nos clássicos, somente propostas × entrada, sem peso/SVM.
Este desenho permite comparar cada fator mantendo os demais iguais.

## Decisão e apresentação

F1 agrupado continua ordenando a seleção final. Empates exatos compartilham
posto; preservar controle se empatado. Entre candidatos empatados sem controle,
usar menor k e ID para execução reprodutível, sem declarar superioridade.
Recalls por classe, perdas de normais, FP, custo e distribuição entre participantes
acompanham a decisão; não impor pesos adicionais na métrica por conveniência.

Relatar separadamente: ganho agregado, ganho nos pequenos, regressões e incerteza.
Não há obrigação de promover candidato; manter controle se nenhum vencer.
Bootstrap pareado por participante, 2000 réplicas seed42, exploratório; não usar
frames como amostras independentes nem p-valores para fabricar significância.

## Regras fechadas após revisão de consistência

Nos painéis de seleção/final, manter referência legada congelada, controle
espacial reajustado e candidata: até três condições por linha. Promoção exige
F1 estritamente maior que ambos os controles na seleção; empate mantém a
referência legada. Deduplicar controles realmente idênticos em entrada/pesos.
Isso evita promover uma candidata somente por vencer um controle mais fraco.

Supressão clássica: preservar ordem e resultados nativos do ramo legado. Depois
de classificar, suprimir somente propostas adicionais com IoU >0,5 contra caixa
já retida do mesmo grupo (0/2 ou 1). Legadas primeiro; adicionais em ordem
lexicográfica (x,y,w,h,source_id), sem comparar respostas de backends diferentes.
Não suprimir novamente caixas legadas entre si. Registrar perdas dessa prioridade
fixa; não ajustá-la pelos resultados. Nos híbridos, NMS por margem e limiar da
referência, com deduplicação exata anterior aos atributos e empates estáveis.

## Fontes técnicas consultadas em 19/10/2026

- [OpenCV: limiarização](https://docs.opencv.org/4.13.0/d7/d4d/tutorial_py_thresholding.html): limiar local e Otsu motivam contrastes de máscara.
- [OpenCV: morfologia](https://docs.opencv.org/4.13.0/d9/d61/tutorial_py_morphological_ops.html): top-hat é diferença entre imagem e abertura.
- [scikit-image: blobs](https://scikit-image.org/docs/stable/auto_examples/features_detection/plot_blob.html): LoG/DoG e escala espacial motivam a grade.
- [scikit-image: watershed](https://scikit-image.org/docs/0.25.x/auto_examples/segmentation/plot_watershed.html): marcadores e distância motivam o contraste de separação.
- [scikit-learn: avaliação aninhada](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html): separar busca e avaliação reduz viés de seleção, sem apagar exposição histórica.

As fontes sustentam as técnicas, não prometem melhora na nossa base. Conferir
APIs contra versões instaladas; não atualizar dependências apenas por documentação.
