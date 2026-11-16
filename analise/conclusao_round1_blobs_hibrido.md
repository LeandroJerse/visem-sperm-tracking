# Blobs híbrido: conclusão do round1

05/10/2026. Primeira rodada após a reorganização autorizada do código.

## Resultado

A margem de 4 pixels venceu pela validação interna do treino. No painel
externo, houve mais acertos e menos FP/FN, mas o resultado ainda não supera
o melhor clássico salvo e não resolve a detecção dos pequenos.

| Medida | Round0, margem 6 | Round1, margem 4 |
|---|---:|---:|
| F1 OOF no treino | 0,482143 | 0,570547 |
| F1 externo | 0,626798 | 0,666667 |
| Precisão externa | 0,601744 | 0,636494 |
| Recall externo | 0,654028 | 0,699842 |
| TP externo | 414 | 443 |
| FP externo | 274 | 253 |
| FN externo | 219 | 190 |
| Pequenos externos | 0/41 | 0/41 |
| Pequenos OOF | 4/93 | 2/93 |

O melhor clássico salvo, s082, tem F1 0,679389, TP 445, FP 232 e FN 188
nesses mesmos 45 quadros. Foi usado como referência existente, sem reexecutar
ou selecionar clássicos a partir desta rodada.

## Contraste e escolha

Cinco margens: controle 6 e contrastes 0, 2, 4 e 8 pixels por lado.
F1 OOF, respectivamente: 0,482143; 0,290559; 0,518687; 0,570547; 0,338276.
SVM linear C=10, corte 1, atributos compactos, detector e filtros preservados.
Os pesos foram ajustados para cada condição somente no treino.

133 quadros de nove participantes e dois folds sem mistura de participantes.
Normalização aprendida no treino de cada fold. A escolha r1c04 foi fixada antes
da avaliação externa nos participantes 12, 30 e 47. IoU >= 0,50, classes 0/2
agrupadas, pareamento exclusivo e contagens somadas antes das métricas.

## Perdas e limites

O F1 melhorou nos vídeos 12 e 30, mas caiu de 0,5740 para 0,4711 no vídeo 47.
O ganho agregado não é uniforme. A margem escolhida reduziu os pequenos
localizados no treino OOF de quatro para dois e não localizou nenhum dos
41 pequenos externos. O ajuste selecionado tem apenas dois exemplos positivos
pequenos e nenhum positivo de aglomerado; F1 externo de aglomerados é zero.

As propostas do gerador escolhido cobrem apenas 2/93 anotações pequenas no
treino, mesmo antes da rejeição pelo SVM. Essa cobertura não exige pareamento
exclusivo e não deve ser confundida com recall de detecção. Ela identifica
um limite do gerador que ajustes apenas do classificador não eliminam.

Dados e folds já observados; nenhuma alegação de teste inédito, significância
estatística ou superioridade geral. Quadros não são indivíduos independentes.

## Arquivos e verificação

- [PDF com gráficos](../resultados/frame-to-frame/blobs_hibrido/round1/batch__20261005T215956555596Z/relatorio.pdf).
- [Resultados e contagens](../resultados/frame-to-frame/blobs_hibrido/round1/batch__20261005T215956555596Z/resumo.json).
- [Plano executado](../resultados/frame-to-frame/blobs_hibrido/round1/batch__20261005T215956555596Z/plano.json).
- [Modelo e parâmetros](../algoritmos/hibridos/modelos/blobs/round1/batch__20261005T215956555596Z/model.json).
- [Auditoria](verificacao_round1_blobs_hibrido.json).
- [Desenho da rodada](plano_round1_blobs_hibrido.md).

665 avaliações OOF e 45 externas reavaliadas a partir das caixas salvas.
Controle OOF do round0 reproduzido; modelo recarregado reproduziu todas as
45 predições externas; fontes e dados conferidos por hashes. Três páginas
do PDF renderizadas e inspecionadas. Código versionado fora de resultados,
nas pastas de histórico dos algoritmos e scripts.

Próximo contraste proposto: reduzir a área mínima de geração, atualmente 32,
mantendo a margem 4 e os demais fatores, com seleção somente no treino.
Round2 ainda não foi iniciado; nenhum vídeo de seleção/final do blobs foi rodado.
