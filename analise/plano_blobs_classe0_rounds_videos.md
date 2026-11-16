# Blobs: novo ciclo com objetivo classe 0 e vídeos

Autorização atual de Leandro em 06/10/2026: reavaliar, completar treinamento do
Blobs, todos os rounds e vídeos; depois indicar amostras e vídeos dos híbridos
para apresentação. Esta autorização cobre execução e documentação das etapas
abaixo. Não garante superioridade nem autoriza alterar a base original.

Arquitetura e numeração: módulo especializado em algoritmos/hibridos/blobs_classe0.py;
executores em scripts/hibridos/; relatórios em scripts/analise/. Novo ciclo
round0–round5, batches distintos dentro das pastas existentes e índice próprio
ciclo_classe0.json. Nenhum resultado antigo apagado ou renomeado.

Métrica: avaliador clássico com IoU >= 0,50, pares exclusivos e classes iguais.
Objetivo principal F1 da classe 0, por somas de TP/FP/FN. Relatar precisão,
recall, classes 1/2 e participantes. Não comparar numericamente F1 agrupado antigo
com F1 novo. Não impor piso de recall dos pequenos na seleção atual. Empates
conservam controle quando presente; entre configurações equivalentes, primeiro
ID apenas estabiliza a escolha, sem alegar superioridade.

Hipótese: treinamento binário classe 0 versus não-classe-0 reduz confusão e
permite calibrar aceitação para indivíduos normais. Anotações de classe 1 e 2
permanecem intactas, mas são exemplos não-alvo no classificador binário. Esse
detector especializado só emite classe 0; FN de classes 1/2 serão explicitados,
não escondidos. Controle continua sendo o SVM multiclasse histórico da base.

Dados: 133 quadros/nove participantes de treino, LOGO. Reutilizar caches de
propostas/atributos congelados por hash (base clara e união com recuperação
escura), sem refazer segmentação de imagens de treino. Scaler dentro de cada
fold, seed 42. Revisão parcial de 151 casos aprovada para uso; só artefatos
explicitamente confirmados e sem sobreposição com anotações expandidas em 50%
podem fornecer negativos adicionais. Conflitos com qualquer anotação não entram;
incertos, possíveis indivíduos e correções de anotação não entram. Negativos
adicionais acompanham o participante, nunca atravessam o fold. Registrar aceitos,
excluídos e deduplicação por quadro/caixa. Não alterar arquivos originais.

## Etapas congeladas antes da execução

- Reavaliação: predições salvas do ciclo anterior e controles clássicos, com
  novas saídas. Nenhum ajuste de modelo nessa etapa.
- Round0: controle histórico versus SVM binário HOG/linear C=1, corte1,5,
  NMS0,5, propostas da base, sem novos negativos. LOGO, nove ajustes binários.
- Round1: melhor condição anterior e binário base versus união clara/escura,
  demais parâmetros iguais. Escolha por LOGO.
- Round2: comparar sem/com negativos revisados, mesma proposta/atributos/C/corte.
  Se os negativos não acrescentarem exemplos confiáveis, registrar ausência
  de contraste e não fabricar efeito.
- Round3: na proposta/política escolhidas, grade atributos compacto20/HOG308,
  kernels linear/RBF, C=0,1/1/10, corte1,5, NMS0,5: 12 regimes, até108 ajustes.
- Round4: regime de maior F1 do round3, cortes -0,5/0/0,5/1/1,5/2 e
  NMS0,3/0,5/0,7: 18 condições, reutilizando os mesmos nove ajustes. Controle
  histórico continua disponível. Não recalibrar usando painel externo.
- Round5: três melhores regimes distintos do round3, cruzados com os cortes/NMS
  do round4, mais controle. Seleção LOGO aninhada dessa grade fixa, até180
  ajustes reais (45 subconjuntos x quatro regimes, incluindo controle). Cache
  de escores limitado a cada modelo/subconjunto. Reproduzir LOGO anterior nas
  interseções. A seleção da proposta e shortlist foi exploratória no mesmo treino:
  a aninhada avalia a grade final, não é estimativa imparcial da busca inteira.

Cada round salva plano, fontes/código por hash, predições, resumos, imagens,
PDF gerado por código com F1 classe0, classes1/2 e variação por participante.
Checagem externa de 45 quadros historicamente observados somente após escolhas
internas; reportar como descritiva, sem realimentar a grade.

## Seleção e vídeos

Treinar modelos completos dos dois melhores regimes binários (melhor corte/NMS
de cada) e do controle histórico. Máximo três candidatos. Seleção em imagens:
60 quadros dos participantes 13/29/52/54, parâmetros já fixados, sem novos treinos
nesses participantes. Executar vídeos de seleção completos desses quatro
participantes para os candidatos, com alinhamento temporal e hashes existentes.
Congelar campeão pelo F1 classe0 agregado dos vídeos de seleção; empate mantém
controle, se empatado. Vídeos finais 14/24/38/82: campeão e controle (um modelo
se campeão for controle), sem ajustar por desempenho final.

A solicitação atual autoriza os vídeos mesmo sem melhora; nesse caso serão
documentação comparativa/experimental, sem promoção indevida ou alegação de
superioridade. Todos os conjuntos possuem exposição histórica; não chamar o
final de teste inédito. Mídias H.264/yuv420p, quadro a quadro, reabertas e
conferidas em contagem/FPS/dimensões, galerias assistir.html. Não são tracking.

Depois, preparar roteiro de apresentação com exemplos fortes e difíceis,
identificando família, configuração, participante, etapa e protocolo. Inspecionar
os vídeos existentes de limiarização híbrida; não inventar vídeos de watershed
híbrido ausentes. Não escolher campeão usando o vídeo final mais favorável.
