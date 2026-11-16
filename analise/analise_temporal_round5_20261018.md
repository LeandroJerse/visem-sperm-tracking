# Comparação temporal após o round5

Registro de 18/10/2026. Os 36 rounds foram computados; os vídeos ainda estão
em execução. Esta análise não representa o resultado dos vídeos finais.

## Protocolo e leitura dos números

O objetivo aprovado é localizar indivíduos das classes 0 e 2 agrupadas,
com pareamento exclusivo e IoU >= 0,50. Trocas 0/2 são erros de classificação,
mas não perdas de localização. As anotações originais foram preservadas.
F1 é calculado depois de somar TP, FP e FN, não pela média dos F1 dos quadros.

No round5, a entrada temporal, C e corte do SVM são escolhidos sem o
participante externo: LOGO externo com nove participantes e LOGO interno
com oito nos híbridos. Os clássicos não recebem treinamento; a entrada é
escolhida nos outros participantes. A shortlist foi explorada anteriormente,
portanto esta comparação continua exploratória, não sendo teste inédito.

| Família | Variante | F1 controle k=1 | F1 seleção interna | Delta TP | Delta FP | Delta FN |
|---|---|---:|---:|---:|---:|---:|
| Limiarização | Clássico | 0,059867 | 0,073736 | +40 | -174 | -40 |
| Limiarização | Híbrido | 0,401698 | 0,415535 | +26 | -97 | -26 |
| Blobs | Clássico | 0,449558 | 0,460672 | +39 | -28 | -39 |
| Blobs | Híbrido | 0,641857 | 0,630937 | -36 | +27 | +36 |
| Watershed | Clássico | 0,410825 | 0,435158 | +36 | -259 | -36 |
| Watershed | Híbrido | 0,496406 | 0,489564 | +25 | +151 | -25 |

A seleção interna pode usar entradas diferentes em cada participante externo.
Não equivale a uma única configuração de k. Os controles híbridos deste round
também têm C e corte escolhidos internamente; não devem ser confundidos com
os modelos históricos congelados usados nos rounds iniciais.

## Interpretação

A limiarização melhora com a agregação, mas o clássico permanece com F1 baixo.
O Blobs clássico apresenta ganho pequeno. No Blobs híbrido, a estratégia
temporal perde indivíduos e acrescenta falsos positivos nesta avaliação.
No Watershed híbrido, os 25 acertos adicionais vêm acompanhados de 151 falsos
positivos adicionais, reduzindo o F1. Logo, aumentar a quantidade de detecções
não demonstra melhora e não justifica promover automaticamente o temporal.

A limitação dos pequenos permanece relevante: nos controles de propostas,
somente 33/93, 7/93 e 9/93 anotações pequenas tinham alguma proposta com
IoU suficiente em limiarização, Blobs e Watershed, respectivamente. Essa é
cobertura não exclusiva de propostas, não recall final. Um SVM posterior
não recupera um indivíduo para o qual não existe proposta adequada.

## Treinamento e verificações

Foram realizados 252 ajustes de pipeline no round4 e 972 no round5,
totalizando 1.224. Normalização foi ajustada somente no treino de cada fold.
As auditorias conferiram grupos, hashes, dimensões, quantidade de amostras
vista pelo scaler e convergência. Há 59 testes aprovados no checkpoint.

Os 12 painéis de imagens posteriores aos rounds foram computados. Suas
métricas foram recalculadas e as anotações salvas conferidas contra as fontes;
os PDFs foram inspecionados integralmente. Os painéis históricos são apenas
diagnósticos. As imagens de seleção escolhem uma alternativa temporal para
comparação com k=1 nos vídeos de seleção. Todos os seis vencedores devem ser
congelados antes de começar qualquer vídeo final.

O resultado final preservará também alternativas que perderem. Não haverá
escolha de configuração pelo desempenho dos vídeos finais. Os dados já têm
exposição histórica, que continuará explicitada nos relatórios.

## Evidências

- `resultados/ciclo_temporal_20261018.json`: batches e andamento canônicos.
- `resultados/ciclo_temporal_20261018.html`: acesso aos PDFs e galerias.
- `analise/auditoria_ciclo_temporal.json`: reconciliação e conferência visual.
- `analise/auditoria_paineis_temporais.json`: 12 painéis de imagens.
- `analise/cobertura_propostas_controles_temporais.json`: cobertura intermediária.

Os seis PDFs do round0 tiveram a página final vazia removida por uma versão
isolada do gerador. As quatro páginas de conteúdo permaneceram idênticas
pixel a pixel; planos, resumos e previsões foram preservados. Evidência:
`analise/correcao_pdfs_round0_temporais.json`. A fonte principal será atualizada
somente depois do processo ativo, que continua com sua versão registrada.

## Atualização: vídeos de seleção do Blobs híbrido

Lote `resultados/videos/blobs_hibrido_temporal/selecao/batch__20261018T181231693594Z`.
Os 5.850 quadros por condição foram reconciliados contra as anotações;
o PDF foi inspecionado e os hashes dos oito MP4 foram conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 59.785 | 49.469 | 63.474 | 0,514251 |
| Máximo k=3 | 65.065 | 53.022 | 58.194 | 0,539184 |

São ocorrências por quadro, não indivíduos distintos. O F1 melhora nos
participantes 13, 52 e 54; cai de 0,7072 para 0,6408 no participante 29.
O recall dos pequenos melhora de 0,0559 para 0,0698, ainda insuficiente.
Este resultado não substitui a comparação aninhada do desenvolvimento:
os participantes e o tipo de avaliação são diferentes.

O tempo acumulado da chamada de inferência foi 338,35 s para k=1 e
403,08 s para máximo k=3, em 5.850 quadros por condição: aproximadamente
57,84 e 68,90 ms/quadro (+19,1%). Não corresponde ao tempo total de execução,
pois leitura, exportação e relatórios ficam fora dessa medição; também há
concorrência com outros processos. Não é uma garantia de desempenho em tempo real.

Inspeção dos MP4: início, meio e fim da condição temporal nos vídeos 13, 29 e
54. O vídeo 54 evidencia caixas detectadas menores que algumas anotações e
respostas sobre regiões aglomeradas; no vídeo 29 há respostas em regiões sem
anotação correspondente. Não se altera a base nem se deduz ausência biológica
dessas regiões. Os critérios de IoU e as anotações permanecem fixados.

Os títulos longos foram conferidos: nenhum caractere dos 48 PDFs iniciais
ultrapassa a página. A falha de diagramação confirmada era a página final
vazia dos seis relatórios do round0, corrigida posteriormente como descrito acima.

## Demais resultados de seleção em vídeos

### Vídeos de seleção: limiarização clássica

Lote `resultados/videos/limiarizacao_temporal/selecao/batch__20261018T181231693614Z`:
5.850 quadros por condição, métricas/anotações reconciliadas, cinco páginas
do PDF inspecionadas e oito hashes de MP4 conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 33.832 | 105.958 | 89.427 | 0,257230 |
| NLM k=7 | 30.570 | 106.920 | 92.689 | 0,234478 |

O temporal perdeu 3.262 TP e adicionou 962 FP. O controle vence nessa seleção.
Nos participantes 29 e 52, ambas as condições produziram apenas uma caixa
de classe 1 por quadro; em k=1, a caixa foi [0,0,640,480] em todos os quadros,
ocupando a imagem inteira. Logo, não houve propostas finais de indivíduos
nesses dois vídeos. É uma falha da referência nessas condições de imagem,
já presente sem agregação; não se deve atribuí-la somente ao processamento
temporal. O diagnóstico usa previsões salvas, sem ajustar o detector.

O tempo de inferência acumulado foi 20,26 s em k=1 e 7.743,72 s com NLM k=7.
Esse custo adicional não se justificou pelo F1 deste painel. Tempos excluem
leitura/exportação/relatórios e incluem condições de concorrência.

### Vídeos de seleção: limiarização híbrida

Lote `resultados/videos/limiarizacao_hibrido_temporal/selecao/batch__20261018T181231693629Z`:
5.850 quadros por condição, métricas e anotações reconciliadas, cinco páginas
do PDF inspecionadas, oito MP4 com hashes conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 59.680 | 17.610 | 63.579 | 0,595166 |
| Mediana alinhada k=7 | 66.643 | 21.523 | 56.616 | 0,630417 |

Ganho agregado de 3,525 pontos percentuais, com mais 6.963 TP e 3.913 FP.
Há melhora em três participantes e pequena perda no 52. O intervalo
bootstrap por participante para delta F1 inclui zero, aproximadamente
[-0,0044; +0,0573]; não demonstra superioridade uniforme. Os pequenos
continuam com baixa recuperação. O tempo de inferência passa de 361,43 s
para 10.017,94 s (27,7 vezes), sem leitura, exportação ou relatórios.

### Vídeos de seleção: Watershed clássico

Lote `resultados/videos/watershed_temporal/selecao/batch__20261018T182642915894Z`:
5.850 quadros por condição; métricas/anotações reconciliadas, cinco páginas
do PDF inspecionadas e hashes dos oito MP4 conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 38.232 | 64.529 | 85.027 | 0,338306 |
| NLM k=9 | 35.604 | 65.107 | 87.655 | 0,317935 |

O controle vence. O temporal perde 2.628 TP e adiciona 578 FP, apesar da
melhora no participante 29. O tempo de inferência acumulado sobe de 261,57 s
para 9.854,63 s (37,7 vezes). A localização de pequenos cai de 133 para 73
ocorrências entre 5.973 anotações pequenas, sem alterar os rótulos originais.

### Vídeos de seleção: Blobs clássico

Lote `resultados/videos/blobs_temporal/selecao/batch__20261018T181231693660Z`:
5.850 quadros por condição; métricas/anotações reconciliadas, cinco páginas
do PDF inspecionadas e hashes dos oito MP4 conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 88.583 | 53.098 | 34.676 | 0,668702 |
| Mediana alinhada k=9 | 88.971 | 53.591 | 34.288 | 0,669405 |

O ganho é de somente 0,0703 ponto percentual, com 388 TP e 493 FP adicionais.
O intervalo bootstrap aproximado para delta F1 é [-0,0047; +0,0044], incluindo
zero. A recuperação dos pequenos cai de 574 para 571 ocorrências. O tempo
de inferência aumenta de 83,23 s para 12.765,07 s (153,4 vezes). O vencedor
formal pelo critério previamente definido é o temporal, mas isso não equivale
a recomendar sua adoção: o benefício é pequeno e incerto, com custo alto.

Neste painel, o Blobs clássico supera o Blobs híbrido (0,669405 contra
0,539184 nas alternativas temporais). São pipelines completos com referências
e propostas próprias; essa comparação não isola o efeito causal do SVM.
Não modificar os modelos a partir dessa observação antes do painel final.

### Vídeos de seleção: Watershed híbrido

Lote `resultados/videos/watershed_hibrido_temporal/selecao/batch__20261018T202346085008Z`:
5.850 quadros por condição; métricas/anotações reconciliadas, cinco páginas
do PDF inspecionadas e hashes dos oito MP4 conferidos.

| Condição | TP | FP | FN | F1 indivíduos |
|---|---:|---:|---:|---:|
| k=1 | 30.614 | 25.645 | 92.645 | 0,341069 |
| NLM k=9 | 30.499 | 30.783 | 92.760 | 0,330539 |

O controle vence. O temporal perde 115 TP e adiciona 5.138 FP. A localização
de pequenos cai de 44 para 5 ocorrências entre 5.973 anotações pequenas.
O tempo de inferência sobe de 326,91 s para 9.338,32 s (28,6 vezes).

## Congelamento e início dos vídeos finais

Os seis congelamentos foram conferidos contra o F1 calculado diretamente
das contagens da seleção; os hashes dos modelos também conferem. Todos
precedem todos os seis planos finais, incluindo o watershed híbrido.
Evidência: `analise/congelamento_temporal_20261018.json`.

| Linha | Escolha congelada |
|---|---|
| Limiarização clássica | k=1 |
| Limiarização híbrida | Mediana alinhada k=7 |
| Blobs clássico | Mediana alinhada k=9 |
| Blobs híbrido | Máximo k=3 |
| Watershed clássico | k=1 |
| Watershed híbrido | k=1 |

O controle e a alternativa continuam sendo exportados no painel final,
inclusive quando a alternativa perdeu. Não há nova escolha pelo F1 final.

## Hipóteses posteriores, sem alteração deste ciclo

Inspeção parcial do Watershed híbrido: o vídeo de seleção 13 da condição
NLM k=9 foi conferido nos quadros 0, 735 e 1469, com muitas omissões visíveis.
As 30 correspondências disponíveis desse participante entre imagens e vídeos
(15 alvos, duas condições) têm caixas, classes, escores e anotações idênticos.
A evidência não indica uma mudança de inferência causada pelo executor de
vídeos. Esse registro foi feito antes do fechamento do lote. A seleção completa,
registrada acima, manteve k=1; não foi decidida por esse participante isolado.

Há também um limite geométrico independente do classificador: para áreas
Ap e Ag das caixas prevista e anotada, IoU <= min(Ap,Ag)/max(Ap,Ag).
Assim, uma razão de áreas acima de 2 ou abaixo de 0,5 torna impossível
atingir IoU >= 0,50 para aquele par, mesmo com posicionamento ideal.
A mediana 2,4706 observada nas propostas da limiarização com centro interno
e pareamento insuficiente corresponde, ilustrativamente, a um teto de IoU
de aproximadamente 0,4048. Não é o IoU mediano de todo o conjunto nem uma
prova de que redimensionar todas as caixas melhorará o detector. Qualquer
calibração futura precisa ser aprendida nos grupos de treino e validada
separadamente, sem alterar o limiar de avaliação ou as anotações.

A documentação primária do [scikit-image sobre blobs](https://scikit-image.org/docs/stable/auto_examples/features_detection/plot_blob.html)
descreve busca em escalas. No LoG em duas dimensões, o raio aproximado é
sqrt(2) vezes sigma; isso não significa que esse raio corresponda ao tamanho
das caixas anotadas nesta base. Uma hipótese futura é ampliar a cobertura
das escalas pequenas e validar separadamente a geometria das caixas,
sempre nos grupos de desenvolvimento, preservando as anotações.

No [Watershed por distância](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_watershed.html),
os marcadores derivados dos máximos da distância orientam a separação de
objetos sobrepostos. A hipótese pertinente ao projeto é medir primeiro se
os indivíduos perdidos estão ausentes da máscara ou dos marcadores; ajustar
o SVM não resolve nenhuma dessas ausências. Marcadores adicionais também
podem fragmentar objetos e aumentar falsos positivos.

Essas são hipóteses inferidas a partir do diagnóstico e das referências,
não melhorias demonstradas nem configurações incluídas retroativamente.
A avaliação temporal em andamento continua com suas entradas congeladas.

Para limiarização, o [guia do scikit-image](https://scikit-image.org/docs/stable/auto_examples/applications/plot_thresholding_guide.html)
e a [documentação do OpenCV](https://docs.opencv.org/4.12.0/d7/d4d/tutorial_py_thresholding.html)
descrevem limiares adaptativos calculados em vizinhanças, úteis quando a
intensidade do fundo varia. A hipótese futura é comparar limiar global,
limiar local e normalização de contraste com controles isolados, verificando
ocupação da máscara e cobertura dos indivíduos antes do SVM. Uma máscara
ocupando todo o quadro deve ser identificada como falha, mas não corrigida
com informações das anotações durante a inferência. Essas fontes não provam
ganho nesta base; janelas e parâmetros devem ser escolhidos no desenvolvimento,
sem consultar os vídeos finais para calibrá-los.

## Painel final — Blobs híbrido

Lote `resultados/videos/blobs_hibrido_temporal/final/batch__20261018T230718785544Z`.
São 5.910 quadros por condição, dos participantes 14, 24, 38 e 82.
Oito MP4, métricas recontadas contra as anotações originais, galeria de
128 imagens e PDF de cinco páginas conferidos.

| Condição | TP | FP | FN | Precisão | Recall | F1 agrupado | Inferência (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| k=1 | 115550 | 26584 | 43902 | 0,812965 | 0,724669 | 0,766282 | 314,93 |
| Máximo k=3, congelado | 120460 | 28163 | 38992 | 0,810507 | 0,755462 | 0,782017 | 370,90 |

Ganho de 1,5735 pontos percentuais, com 4.910 TP adicionais e 1.579 FP
adicionais. O intervalo exploratório de 95% do delta, por bootstrap de
quatro participantes (2.000 réplicas, seed 42), é [0,006929; 0,018319].
O participante 14 piora de 0,632164 para 0,6218; os demais melhoram.

O resultado agregado não resolve os pequenos: entre 2.936 anotações da
classe 2, o controle localiza zero e o temporal localiza apenas duas
(recall 0,000681). Todas essas anotações pertencem ao participante 82.
As contagens são ocorrências por quadro, não indivíduos únicos.
Este painel tem participantes diferentes da seleção, portanto o aumento
de F1 entre seleção e final não mede o efeito temporal. O contraste válido
está nas duas condições deste mesmo painel. Os dados já foram expostos
historicamente; não se apresenta este painel como teste inédito.

### Inspeção parcial do vídeo final 14 — limiarização clássica

Nos 1.470 quadros salvos desse participante, tanto k=1 quanto NLM k=7
produzem uma única caixa `[0, 0, 640, 480]`, classe 1. A conferência visual
dos quadros 0, 735 e 1469 confirma o alinhamento dos painéis e a ausência
de localização dos indivíduos. É uma falha do detector já presente no
controle, não uma falha de apresentação do vídeo. O lote final completo
ainda está em execução; esta observação não altera as configurações
congeladas nem autoriza calibrar parâmetros sobre esse participante.

## Painel final — limiarização clássica

Lote `resultados/videos/limiarizacao_temporal/final/batch__20261018T230718785447Z`.
5.910 quadros por condição; oito MP4 e PDF de cinco páginas conferidos,
métricas recontadas e 128 imagens reconciliadas com as previsões salvas.

| Condição | TP | FP | FN | Precisão | Recall | F1 agrupado |
|---|---:|---:|---:|---:|---:|---:|
| k=1, congelado | 3360 | 181380 | 156092 | 0,018188 | 0,021072 | 0,019524 |
| NLM k=7, comparação | 6756 | 125853 | 152696 | 0,050947 | 0,042370 | 0,046264 |

Ambos são insuficientes. A alternativa supera o controle neste painel,
mas perdeu na seleção; não se altera a escolha congelada retrospectivamente.
Nenhuma condição localiza anotações da classe 2. Os participantes 14 e 38
têm F1 de indivíduos zero. O intervalo exploratório do delta é
[0,000000; 0,035976], com apenas quatro participantes.

A diferença entre painéis evidencia sensibilidade às amostras; não é prova
de generalização. A inspeção do vídeo 14 e a contagem das caixas mostram
falha de segmentação já presente no controle, não apenas na agregação.

### Mecanismo observado da falha do limiar global

Diagnóstico limitado a três imagens já salvas do participante final 14
(quadros 0, 700 e 1469), mantendo exatamente o limiar manual 90 claro e
fechamento elíptico 5x5, uma iteração. Entre 98,10% e 98,40% dos pixels
estão acima do limiar; o maior componente após o fechamento ocupa entre
99,71% e 99,83% da imagem. Isso explica a caixa de quadro inteiro e a
classificação por área como aglomerado. Evidência reproduzível em
`analise/diagnostico_limiarizacao_final_congelada.json`, com hashes das imagens.
Não houve busca de limiar, treinamento nem mudança da escolha congelada.
Esse diagnóstico explica a falha nessa amostra; não mede a eficácia de uma
correção futura nem autoriza usar o painel final para selecioná-la.

## Painel final — limiarização híbrida

Lote `resultados/videos/limiarizacao_hibrido_temporal/final/batch__20261018T230718785502Z`.
5.910 quadros por condição, oito MP4, 128 imagens e cinco páginas de PDF
conferidos; métricas recontadas sem alteração das previsões ou anotações.

| Condição | TP | FP | FN | Precisão | Recall | F1 agrupado | Inferência (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| k=1 | 53370 | 36600 | 106082 | 0,593198 | 0,334709 | 0,427949 | 345,3 |
| Mediana alinhada k=7, congelada | 59031 | 42087 | 100421 | 0,583783 | 0,370212 | 0,453091 | 9715,0 |

Ganho de 2,5142 pontos percentuais, com 5.661 TP adicionais e 5.487 FP
adicionais. Os quatro participantes melhoram. O intervalo exploratório
de 95% do delta é [0,015202; 0,036492], por bootstrap de participantes
(2.000 réplicas, seed 42). O custo de inferência é aproximadamente 28,1 vezes.

A cobertura da classe 2 permanece 3/2.936 (recall 0,001022) em ambas
as condições, e as três localizações recebem classe prevista 0. Por isso
contam como TP de localização agrupada e erro de classificação, não como
acerto estrito da classe 2. A melhora não resolve a detecção dos pequenos.

## Painel final — Watershed clássico

Lote `resultados/videos/watershed_temporal/final/batch__20261018T232040710416Z`.
5.910 quadros por condição, oito MP4, 128 imagens e cinco páginas de PDF
conferidos; métricas recontadas sem alterar o resumo original.

| Condição | TP | FP | FN | Precisão | Recall | F1 agrupado | Inferência (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| k1 | 92520 | 68505 | 66932 | 0.574569 | 0.580237 | 0.577389 | 266.34 |
| nlm_k9 | 94969 | 63229 | 64483 | 0.600317 | 0.595596 | 0.597947 | 9720.66 |

O controle k=1 continua selecionado porque venceu a etapa de seleção.
NLM k=9 melhora 2,0558 pontos percentuais no final e nos quatro participantes,
com intervalo exploratório do delta [0,009888; 0,064067]. Essa observação
não muda retroativamente o congelamento.

O ganho agrupado acompanha perda de pequenos: k=1 localiza 445/2.936
(recall 0,151567), enquanto NLM localiza 425/2.936 (recall 0,144755).
Desses pequenos localizados, apenas 8 e 17, respectivamente, recebem
classe prevista 2; os demais continuam TP de localização e erro de classe.
O custo de NLM é aproximadamente 36,5 vezes o controle, nesta execução
concorrente; isso não é um benchmark isolado de desempenho.

## Painel final — Blobs clássico

Lote `resultados/videos/blobs_temporal/final/batch__20261018T230718785425Z`.
5.910 quadros por condição, oito MP4, 128 imagens e cinco páginas de PDF
conferidos; métricas recontadas sem alterar o resumo original.

| Condição | TP | FP | FN | Precisão | Recall | F1 agrupado | Inferência (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| k=1 | 76736 | 77087 | 82716 | 0,498859 | 0,481248 | 0,489895 | 108,81 |
| Mediana alinhada k=9, congelada | 77829 | 76173 | 81623 | 0,505377 | 0,488103 | 0,496590 | 12798,70 |

Ganho de 0,6694 ponto percentual; intervalo exploratório do delta
[0,004696; 0,015010]. Os quatro participantes melhoram ligeiramente.
O ganho exige aproximadamente 117,6 vezes o tempo de inferência do controle.

A cobertura dos pequenos cai de 30/2.936 (recall 0,010218) para 27/2.936
(recall 0,009196); todas essas localizações recebem classe prevista 0.
O congelamento pela seleção é preservado, mas o ganho pequeno e o custo
elevado não sustentam ativação prática automática. As medições de tempo
foram feitas com processos concorrentes, não em benchmark isolado.

No mesmo painel final, o pipeline Blobs híbrido congelado atinge 0,782017,
contra 0,496590 do clássico congelado. Isso compara pipelines completos
com configurações e propostas diferentes, não o efeito causal isolado do SVM.

## Painel final — Watershed híbrido

Escolha congelada: k1; 5.910 quadros por condição, oito MP4 e PDF de cinco páginas conferidos.

| Condição | TP | FP | FN | F1 | Pequenos localizados |
|---|---:|---:|---:|---:|---:|
| k1 | 81600 | 27394 | 77852 | 0.607943 | 1/2936 |
| nlm_k9 | 88466 | 30163 | 70986 | 0.636261 | 0/2936 |

Delta final temporal-controle: +2.8317 p.p.; intervalo exploratório 95% [0.015372724695825513, 0.041425126475738594]; custo 25.9 vezes. K1 permanece escolhido pela seleção, sem escolha retrospectiva pelo final.

Síntese completa em [PDF](conclusao_ciclo_temporal_20261018.pdf).
