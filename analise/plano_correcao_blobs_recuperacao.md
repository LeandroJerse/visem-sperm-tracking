# Correção do Blobs: recuperação, treino e seleção

Data: 05/10/2026. Autorização: “planeje e faça estas correções ... busque na
internet ... melhore o código ... forma de escolher novas configs”.

Escopo desta etapa: pesquisa, implementação no fluxo existente, testes de
comportamento e conferência limitada da geração de propostas no treino. Não
promover modelo, apagar histórico, executar vídeos ou iniciar uma nova sequência
de rounds. A numeração da próxima sequência continua pendente de definição.

## Evidência e desenho

O round5 escalas/LOGO obteve F1 externo 0,677419, porém 0/41 pequenos. Somente
7/93 pequenos do treino têm proposta adequada; as sete propostas positivas vêm
de um participante. A variante escura localizou 76/93 pequenos OOF, com muitos
FP. A busca anterior retinha apenas o maior F1 a cada passo e reutilizava os folds
para escolha e descrição do desempenho.

1. Preservar o gerador congelado `blobs_escalas.py`. Acrescentar um componente
   da mesma família em `algoritmos/hibridos/blobs_recuperacao.py`: passagem base
   clara e passagem de recuperação escura configurável, geometria separada e
   cotas por passagem. Preservar todas as propostas da base; deduplicar caixas
   idênticas sem suprimir hipóteses de geometria antes do SVM. Registrar origem,
   propostas sem limite e perdas por limite. Sem combinar famílias distintas.
2. Reutilizar atributos e SVM. Permitir corte de aceitação por passagem com NMS
   final conjunto. Margens de SVM não são probabilidades; cortes só podem ser
   escolhidos na validação interna. Controle sem recuperação reproduz o anterior.
3. Mineração de negativos difíceis: somente propostas explicitamente revisadas
   como negativas, longe das anotações expandidas e vinculadas por hashes aos
   pixels/anotações. Ausência de anotação não autoriza rótulo negativo. Treinar
   modelo inicial nos exemplos conservadores, escolher negativos revisados com
   maior margem dentro do treino do fold e reajustar o scaler/SVM. Uma passagem,
   até 20 por quadro nesta implementação; orçamento configurável e rastreado.
   Sem revisão disponível, registrar zero negativos difíceis, não inventá-los.
4. Seleção: avaliação pareada nas mesmas amostras, fronteira de Pareto para F1,
   recall total e recall de pequenos, com empates explícitos. Retenção do controle
   quando nenhum candidato tem F1 maior sem perder recall total/pequenos. Nenhum
   peso agregado novo. A fronteira preserva alternativas de investigação; não
   promove automaticamente uma configuração com muitos pequenos e F1 ruim.
5. Implementar LOGO aninhado: em cada participante externo ao fold, escolher
   configurações exclusivamente pelos participantes internos; depois avaliar o
   escolhido no participante deixado fora. Seleção final usa LOGO de todo o treino
   separadamente. Não escolher por resultados externos agregados. Controle de
   orçamento de ajustes antes de iniciar e rejeição de dados de seleção/finais.
   Dados já observados continuam historicamente expostos; aninhamento não apaga isso.

## Alternativas consideradas

- Só alterar pesos ou C do SVM: não recupera indivíduos sem caixas adequadas.
- União indiscriminada de todas as propostas: amplia cobertura e FP, mistura
  efeitos e pode consumir o orçamento com uma passagem. Preferir cotas separadas
  e contrastes fixos base/recuperação/mineração/combinação.
- Busca adaptativa grande/Bayesiana: custo e viés de busca desnecessários antes
  de resolver geração/rótulos. Começar com grade pequena de contrastes explícitos;
  manter alternativas não dominadas para planejar próximos testes.

## Verificação autorizada nesta etapa

Testes sintéticos: claros/escuros e bordas, preservação do controle, deduplicação,
cotas, configurações inválidas, hashes de revisão, exclusão de ambíguos, ausência
de vazamento entre participantes, orçamento, fronteira/empates e integração
com treino, inferência e serialização. Seis testes do candidato anterior também
devem passar, sem alterar seus fontes.

Conferência de propostas: usar somente os 133 quadros/nove participantes do
manifesto de treino já existente; quatro condições previamente fixadas:
base round5; base + recuperação escura margem 2; margem 6; margem 10, com
repetibilidade 2, escala 1 e 192 propostas por passagem. Máximo 532 avaliações
de propostas, sem SVM, seleção externa ou vídeos. Medir cobertura IoU >= 0,50,
contagem de propostas e suporte de pequenos por participante. Cobertura não é
recall/F1 final; não escolher modelo a partir dela. Encerrar após esses contrastes.

O script de seleção será conferido de ponta a ponta em dados sintéticos; o
treinamento aninhado completo na base é uma etapa experimental posterior. Os
próximos rounds devem congelar grade, orçamento, manifestos, fontes, destino e
PDF automático antes de executar. Não reutilizar o executor congelado anterior
com novas implementações para alegar reprodução dos resultados antigos.

## Pesquisa e aplicação

- [scikit-image: blob detection](https://scikit-image.org/docs/stable/api/skimage.feature.html):
  LoG/DoG assumem blobs claros; inverter a imagem permite investigar escuros.
  Escala detectada e caixa anotada têm definições distintas. Resposta/escala
  precisam de validação local, não de valores “ótimos” retirados de outra base.
- [scikit-learn: nested versus non-nested CV](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html):
  separar otimização de parâmetros da avaliação reduz o viés de seleção.
- [scikit-learn: validação por grupos](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data):
  manter participantes inteiros em cada partição.
- [Felzenszwalb et al., Object Detection with Discriminatively Trained Part-Based Models](https://www.cs.princeton.edu/courses/archive/fall13/cos429/papers/Felzenszwalb10.pdf):
  mineração iterativa de exemplos difíceis para SVM. Aqui a adaptação é limitada
  a negativos revisados, pois anotações ausentes não provam fundo.

As fontes fundamentam as técnicas; não garantem ganho nesta base. Fronteira de
Pareto, cotas por passagem e os contrastes acima são decisões de engenharia
para este problema, não conclusões empíricas dos artigos sobre nossos dados.
