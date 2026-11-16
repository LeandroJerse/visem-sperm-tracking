# Round2: cortes da recuperação

Autorizado em 06/10/2026 por continuidade da comparação proposta. Hipótese:
um corte de recuperação mais restritivo reduz falsos positivos; comparar esse
efeito com e sem os 16 negativos humanos, preservando o controle sem recuperação.

Grade congelada: r2c01 controle r0c01; r2c02-05 recuperação margem6 sem mineração,
cortes0/1,5/3/6; r2c06-09 a mesma recuperação com uma passagem de mineração,
cortes0/1,5/3/6. Corte da base permanece1,5; HOG, C=1, SVM linear e propostas
inalterados. Grade exploratória crescente na escala de margem, não probabilidade.
Não ampliar a grade após observar resultados.

LOGO aninhado sobre133 quadros de nove participantes. A cada fold externo,
seleção por LOGO interno dos outros oito. Critério já usado: F1 estritamente
maior que o controle sem queda de recall total/pequenos; empate não resolvido
mantém controle. Escolha final usa LOGO dos nove; métricas externas da regra
aninhada e métricas internas de seleção devem ser distinguidas.

Até180 ajustes reais:45 subconjuntos por cada um dos três regimes de treino
(controle, recuperação sem mineração, recuperação com atédois ajustes).
Os quatro cortes compartilham o mesmo modelo por subconjunto/regime. Cache
somente desta execução; nunca compartilhar modelos entre grupos distintos.
Modelos completos existentes reutilizados com hashes verificados, alterando
somente o corte de inferência em novas cópias; nenhum novo ajuste completo.

Caches de atributos anteriores: conferir fontes/dados e comparar recuperação
com cache original; validar revisões novamente com pixels/caixas/hashes. A
verificação de controles exige reproduzir LOGO de r0c01 e das duas condições
do round1, além das predições externas em corte0.

Após escolher internamente, avaliar apenas a escolha e os três controles
no painel externo de45 quadros, historicamente observado. Cinco clássicos
reutilizados como referências. Nenhum vídeo final ou promoção automática.
Salvar predicões OOF finais das nove condições e da regra aninhada; reconstruir
as métricas a partir dos JSON. Salvar modelo da escolha e controles em
algoritmos/hibridos/modelos/blobs/round2/batch__UTC.

Limitações: recortes humanos foram escolhidos por modelo de todo o treino;
há exposição histórica e seleção adaptativa anterior. O aninhamento separa
o ajuste e a escolha de corte nesta rodada, sem apagar esse histórico.
Sem alegação de significância. Arquivar fontes, hashes, versões, plano e PDF
automático com gráficos de F1/recall/pequenos e comparações por participante.
