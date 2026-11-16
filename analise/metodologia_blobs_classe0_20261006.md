# Blobs híbrido especializado na classe 0

## Objetivo e referência

O ciclo autorizado em 06/10/2026 usa F1 da classe original 0 como objetivo.
Classes 1 e 2 permanecem nas anotações e são avaliadas separadamente. Uma
previsão 2 sobre uma anotação 0 não é acerto da classe 0. O avaliador clássico
faz pareamento exclusivo de mesma classe com IoU mínimo de 0,50; TP, FP e FN
são somados antes de calcular precisão, recall e F1. A base não foi modificada.

## Treinamento

O detector de Blobs gera propostas geométricas. Cada proposta recebe atributos
compactos (20) ou atributos com HOG (308). O novo SVM aprende a distinguir
classe 0 de não-classe-0; não é um classificador das três classes. Propostas
rotuladas 1/2 e fundo conservador são exemplos negativos, propostas ambíguas
são excluídas. Essa conversão ocorre apenas no alvo binário de treinamento.

A amostragem de fundo usa seed determinística e limita a quantidade por quadro
a max(20, três vezes a quantidade de propostas positivas), respeitando a
disponibilidade. Há negativos adicionais previamente auditados. Normalização
dos atributos é ajustada somente no treino de cada fold, dentro do pipeline
do SVM; o estimador usa balanceamento de classes.

Foram usados 133 quadros de nove participantes, com LOGO: cada participante
é validado por um modelo que não o usou no treinamento. Modelos equivalentes
por subconjunto são reutilizados; variar corte/NMS não exige novo treinamento.
O ciclo inteiro realizou 283 ajustes, incluindo modelos finais completos.

As 151 revisões humanas foram tratadas como evidência auxiliar. Dos 63 casos
marcados como artefatos, 41 foram admitidos como negativos seguros e 22 foram
excluídos por conflito geométrico com anotações. O contraste do round2 não
melhorou o F1 e a configuração escolhida não incorporou esses novos negativos.

## Sequência de rounds

| Round | Contraste | Melhor F1 LOGO |
|---|---|---:|
| round0 | Controle multiclasse versus binário | 0,6385 |
| round1 | Propostas claras versus união clara/escura | 0,6385 |
| round2 | Sem/com negativos da revisão | 0,6385 |
| round3 | Atributos, kernel linear/RBF e C | 0,6442 |
| round4 | Corte de aceitação e supressão de caixas | 0,6538 |
| round5 | Grade final dos três regimes mais promissores | 0,6581 |

O controle atingiu F1 0,6077. O maior F1 da grade não é uma estimativa
independente: a própria validação foi usada para escolher parâmetros.
No round5 também se avaliou a regra de seleção com LOGO aninhado, que atingiu
F1 0,6515. A escolha anterior de propostas e atributos foi exploratória nos
mesmos participantes, portanto a avaliação aninhada não elimina todo o viés
da busca. Um bootstrap descritivo pareado por participante (seed42, 10.000
réplicas) produziu diferença de F1 de 0,0437 e intervalo percentil de 95%
[0,0123; 0,0746]. Isso não comprova generalização para uma base inédita.

O ganho veio principalmente da redução de falsos positivos, com perda de
recall. Não interpretar a melhora de F1 como aumento da quantidade de indivíduos
encontrados. No painel externo histórico de 45 quadros, o controle atingiu
0,6995 e a configuração escolhida internamente atingiu 0,7127.

## Seleção e vídeos

Os dois melhores regimes binários e o controle foram treinados nos nove
participantes completos. Os candidatos são s000 (controle), s001 (HOG linear,
C10) e s002 (HOG linear, C1); os binários usam corte2 e NMS0,3. Os parâmetros
não são ajustados nas 60 imagens de seleção dos participantes 13/29/52/54.

Os vídeos completos desses participantes escolhem o campeão pelo F1 agregado
da classe 0. Antes dos vídeos finais 14/24/38/82, o campeão é congelado e
comparado com o controle. Os vídeos finais não escolhem nem recalibram o modelo.
Todos esses dados possuem exposição histórica. Detecção quadro a quadro não
é rastreamento, contagem de identidades únicas nem estudo de motilidade.

O índice de artefatos é resultados/frame-to-frame/blobs_hibrido/ciclo_classe0.json.
Cada round mantém plano, predições, resumos, imagens e PDF. Os arquivos anteriores
foram preservados. O índice visual final é analise/apresentacao_tcc_classe0.html.

## Fechamento dos vídeos

Campeão s002: F1 0,526636 nos vídeos de seleção, contra 0,505038 do controle.
Nos 5.910 quadros finais, F1 0,766655 contra 0,734824 do controle híbrido.
Os cinco clássicos foram reavaliados a partir das caixas salvas com a mesma
regra, anotações e plano de vídeo: melhor F1 descritivo 0,598938 (s084).
A melhora do novo híbrido sobre o controle é de 0,031831 no F1. Sua precisão
é 0,769388, contra 0,660453, e seu recall é 0,763941, contra 0,828069.
São 30.793 falsos positivos a menos e 10.037 acertos a menos, por quadro;
não são contagens de indivíduos únicos. Não houve nova seleção usando o final.

Há 12 MP4 de seleção e 8 finais; todos reabertos e integralmente decodificados,
com FPS, dimensões e contagens conferidos. Os resumos foram reconstruídos dos
JSONL salvos; testes adicionais recalcularam exatamente os pareamentos dos
três modelos no vídeo13 e dos dois modelos no vídeo24. PDFs renderizados e
conferidos visualmente. A apresentação HTML teve todos os links locais
conferidos, mas não houve verificação visual dela no navegador.
