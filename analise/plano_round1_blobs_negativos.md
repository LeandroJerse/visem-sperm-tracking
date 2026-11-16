# Round1: efeito dos negativos revisados

Autorização: em 06/10/2026, continuar o próximo passo explicado: testar o efeito
dos negativos confirmados. Continuação do ciclo de recuperação iniciado no round0.

Hipótese: os 16 negativos revisados reduzem falsos positivos da recuperação com
margem 6, preservando os pequenos. Comparação pareada fixa: r1c01 reproduz r0c03;
r1c02 difere somente por uma etapa de mineração revisada. Mesmos HOG, SVM linear
C=1, cortes e propostas. Mineração: uma passagem, até20 por quadro, margem>=-1,
parâmetros já preparados. n011/n012 não entram como negativos nem positivos.

133 quadros de nove participantes, LOGO fixo, sem busca de hiperparâmetros.
Cada fold incorpora decisões apenas dos seus participantes de treino. Até27
ajustes de pipeline nos folds e três completos (30 no total). Reextração das
propostas para validar sua identidade; sem reutilização cega de cache.
45 imagens externas historicamente expostas: comparação descritiva, sem seleção.
Referências adicionais: controle r0c01 e cinco clássicos já calculados, com
hashes e origem, explicitamente identificados como resultados reutilizados.

Critério: reportar deltas pareados de F1, precisão, recall, TP/FP/FN e pequenos,
inclusive por participante. Não promover automaticamente. Ganho de F1 com perda
de recall total/pequenos não satisfaz o critério anterior. Sem nova busca ou vídeos.

Limitação: recortes foram escolhidos por um modelo ajustado em todo o treino.
LOGO impede que exemplos do participante avaliado entrem no ajuste, mas não
desfaz exposição histórica ou a seleção adaptativa dos recortes. Avaliação
exploratória; não afirmar independência completa nem significância.

Saídas: round1/batch__UTC, modelos em algoritmos/hibridos/modelos/blobs/round1,
scripts em scripts/hibridos e scripts/analise. Arquivar fontes, preservar originais,
salvar predições/traços por fold, reavaliar JSON, verificar modelo recarregado,
reproduzir controle anterior e gerar PDF automaticamente, conferindo cada página.
