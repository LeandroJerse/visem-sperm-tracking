# Emenda de geometria antes de concluir round1

Evidência de treino do round0: centros de propostas dentro de75/93 caixas pequenas no DoG e LoG, mas IoU>=0,50 em apenas1/93 antes do limite. O limite também perde315 normais no DoG e390 no LoG. O SimpleBlob tem centros dentro de40/93 pequenos e cobertura IoU de5/93. Não atribuir essa perda apenas à SVM.

Medição dos tamanhos anotados no treino: normais mediana21x20 pixels; pequenos19x17 pixels. Portanto, a classe pequena não implica caixa de poucos pixels; margens de0–4 frequentemente ficam aquém da geometria anotada. A geometria foi examinada apenas no treino, mantendo a classificação e os folds.

Alteração prospectiva: round1 passa de9 condições do único gerador escolhido para27 condições: cada um dos3 geradores x escalas0,75/1/1,25 x margens2/6/10. O controle original fica primeiro e reproduzido; nenhuma escolha usa o painel externo. A escolha de backend será revista após essa comparação, evitando confundir método com caixa inadequada. Orçamento total até49 condições no ciclo, sem expandir rounds2–5. Continuidade permanece no escopo autorizado de testar novas abordagens até round5.

A primeira tentativa parcial de round1 foi interrompida explicitamente e preservada com motivo no execucao.json. Não é tratada como rodada concluída nem apagada. A nova grade é outro batch do mesmo round1, com referência à emenda e novo snapshot de scripts. O código de geração, atributos, treino, avaliador e as entradas não mudaram: caches de extração/folds continuam válidos para configurações idênticas. round5 força refazer ajustes de fold e compara predições exatamente.

O plano original e as evidências do round0 permanecem intactos. Esta emenda não foi pré-registrada antes de round0; é adaptação explícita baseada no treino. Não alegar CV aninhada ou generalização independente.
