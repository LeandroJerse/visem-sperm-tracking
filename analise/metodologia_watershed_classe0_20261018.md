# Watershed híbrido — ciclo da classe 0

Execução autorizada em 18/10/2026. Fontes e anotações originais preservadas.
Índice operacional: `resultados/frame-to-frame/watershed_hibrido/ciclo_classe0.json`.

## Objetivo e medição

A prioridade é F1 da classe original 0. Pareamento exclusivo com IoU ≥ 0,50,
exigindo a mesma classe, pelo avaliador dos clássicos. Trocar 0 por 2 não é
acerto da classe 0. Classes 1 e 2 permanecem na referência e são relatadas
separadamente. TP, FP e FN são somados antes de calcular precisão, recall e F1.
Os candidatos binários emitem somente 0; não são classificadores das três classes.

## Dados e separação

- Desenvolvimento: 133 imagens dos participantes 11, 15, 19, 21, 22, 23, 35,
  36 e 60. Normalização e SVM ajustados apenas no treino de cada fold.
- Painel histórico descritivo: 45 imagens de 12, 30 e 47, consultado após a
  escolha interna de cada round. Não usado para mudar a grade.
- Seleção: 60 imagens e vídeos completos de 13, 29, 52 e 54, 5.850 quadros
  por modelo. Três modelos seguem para os vídeos, sem ajuste de parâmetros.
- Final: vídeos de 14, 24, 38 e 82, 5.910 quadros por modelo. Apenas campeão
  congelado na seleção e controle; se o controle vencer, não duplicar seus vídeos.

Esses dados já foram vistos em experimentos anteriores. A separação atual
evita mistura de participantes no ajuste, mas não transforma os dados em
teste inédito. Quadros vizinhos não são observações estatísticas independentes.

## Formação do treino

O watershed gera propostas sem consultar anotações. Para rotulá-las no treino,
uma proposta precisa sobrepor exatamente uma anotação em IoU ≥ 0,50 para
receber sua classe. Múltiplas propostas do mesmo objeto podem ser positivas.
Propostas ambíguas não entram no ajuste. Fundo exige ausência de sobreposição
com caixas anotadas expandidas em 50%, além de filtros de homogeneidade.
Isso representa fundo relativo às anotações, não confirmação biológica.

No SVM binário, classe 0 é positiva e classes 1/2/fundo são negativas; nenhuma
anotação original é reescrita. Por imagem, preservam-se todas as propostas
rotuladas 0/1/2 e amostram-se negativos de fundo até o maior entre 20 e três
vezes a quantidade de propostas positivas 0. A amostragem é determinística
(seed 42 combinada com participante e quadro). Acrescentam-se até 40 recortes
homogêneos de fundo, distantes das anotações, por imagem. Não usamos a revisão
humana feita para Blobs neste treinamento de watershed.

O pipeline aprende `StandardScaler` e SVM com pesos balanceados dentro de
cada fold. Foram comparados atributos compactos de 20 dimensões e atributos
de 308 dimensões incluindo HOG; kernels linear/RBF; C=0,1/1/10. RBF usa
gamma `scale`. O corte atua no escore do SVM, não em probabilidade calibrada.
Depois do corte, NMS remove caixas redundantes.

## Rodadas e seleção

Round0 histórico foi apenas reavaliado com classe 0, sem repetir treinamento;
seu OOF usa dois folds agrupados e não é diretamente equivalente ao LOGO novo.
Rounds1–5 mantêm um controle multiclasse, com as mesmas amostras e avaliador.

| Round | Contraste | Condições | Maior F1 interno |
|---|---|---:|---:|
| 1 | Controle versus SVM binário, propostas base | 2 | 0,441397 |
| 2 | Fração de semente 0,75/0,50 × área mínima 120/60 | 5 | 0,445187 |
| 3 | Atributos, kernel e C na proposta escolhida | 13 | 0,446292 |
| 4 | Corte do escore e NMS no melhor regime | 19 | 0,470311 |
| 5 | Três regimes finalistas × cortes/NMS, mais controle | 55 | 0,481355 |

O controle tem F1 LOGO 0,441397. O melhor candidato interno é compacto,
linear C=1, semente 0,50, área mínima 120, corte 2 e NMS 0,30. Seu ganho
interno de F1 vem de reduzir FP de 2.015 para 1.119, com perda de TP de
1.384 para 1.265. Precisão sobe de 0,407179 para 0,530621; recall cai
de 0,481894 para 0,440460. Portanto, não houve aumento do número de indivíduos
localizados nessa comparação interna.

LOGO deixa um participante fora por vez. No round5, a escolha interna ocorre
dentro dos oito restantes (sete no ajuste de cada fold interno), e a condição
escolhida é aplicada no participante externo. F1 aninhado: 0,474991.
A shortlist veio de rounds anteriores sobre os mesmos nove participantes:
essa avaliação não elimina a exposição anterior da escolha de propostas e atributos.
Foram 291 ajustes com reaproveitamento de modelos/escores por regime e subconjunto.

Bootstrap exploratório pareado por participante, 20.000 réplicas, seed 42:
diferença de F1 da regra aninhada contra controle = +0,033594, intervalo
percentil de 95% [0,006374; 0,070457]. Não usar esse intervalo como prova de
generalização: a shortlist é exploratória e existe exposição histórica.

## Limitação principal

Antes do SVM, a cobertura exclusiva das propostas de classe 0 no treino foi
48,71% (base), 48,92% (semente 0,50), 49,58% (área 60) e 49,72% (ambos).
Essas taxas são limites de cobertura geométrica das propostas neste conjunto,
não recall final. A redução de área quase não recuperou indivíduos e aumentou
propostas espúrias. O SVM não consegue recuperar uma caixa que não foi gerada.

## Artefatos e verificações

Código novo em `algoritmos/hibridos/watershed_classe0.py`; executor em
`scripts/hibridos/ciclo_watershed_classe0.py`; fluxo de vídeos em
`scripts/hibridos/videos_watershed_classe0.py`. Modelo multiclasse anterior
em `algoritmos/hibridos/watershed.py`, preservado. Inferência não depende de
predições de Blobs ou limiarização.

Cada round tem plano, hashes, predições, resumo, PDF gerado por código e galeria
comparativa. A reavaliação e rounds/seleção somam 4.075 imagens. O controle e
três líderes têm todos os quadros; demais condições têm um quadro por participante.
OOF, avaliação aninhada e painel externo são identificados separadamente.

Os PDFs revisados mantêm `relatorio_layout_inicial.pdf` e um registro de
revisão; não houve novo treino para melhorar a documentação. Todas as 60 páginas
de reavaliação, rounds e seleção em imagens foram renderizadas e inspecionadas.
Uma falha de resolução de caminhos Windows/POSIX na galeria de seleção foi
corrigida: hashes originais iguais; recuperação somente das predições salvas.

## Seleção em vídeos e congelamento

Os 12 MP4s de seleção foram concluídos e integralmente decodificados.

| Modelo | Precisão 0 | Recall 0 | F1 0 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| s000 — controle | 0,410033 | 0,316679 | **0,357360** | 37142 | 53441 | 80144 |
| s001 — compacto C=1 | 0,472118 | 0,273724 | 0,346535 | 32104 | 35896 | 85182 |
| s002 — compacto C=10 | 0,466962 | 0,285064 | 0,354014 | 33434 | 38165 | 83852 |

O controle foi congelado como campeão **antes** da avaliação final. A melhora
interna não se confirmou na seleção: os candidatos elevaram precisão mas
perderam recall e F1. Nenhum novo SVM substituiu o controle. Conforme o plano,
os quatro vídeos finais são do controle, sem duplicar a mesma configuração
como "controle" e "campeão" e sem avaliar candidatos rejeitados para mudar a escolha.

**Situação final:** ciclo concluído, 16 MP4s, 10 PDFs/80 páginas e 35 testes
aprovados. Híbrido preservado F1 final0,613798; melhor clássico descritivo
s0980,592485. Os novos candidatos não venceram a seleção e não substituíram
o controle. [Conclusão e conferências](conclusao_watershed_hibrido_classe0.md).
