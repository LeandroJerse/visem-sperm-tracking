# Novo ciclo Blobs: round0 de recuperação

Autorizado em 06/10/2026: continuar treinamento/comparação e iniciar novo ciclo
no round0, em batches separados dos antigos. Não apagar nem promover o anterior.

Grade fixa: quatro condições do plano executável recuperação/revisão2, sem
mineração (ainda não existem negativos revisados). IDs r0c01 controle,
r0c02 recuperação escura margem2, r0c03 margem6, r0c04 margem10. Demais parâmetros
iguais ao plano preparado. Não ampliar a grade após os resultados.

Treino: mesmos133 quadros/nove participantes. LOGO aninhado de escolha/avaliação,
até180 ajustes de pipeline; mais quatro ajustes completos para salvar cada
condição. Normalizadores, seleção e eventuais amostragens dentro do treino.
Escolha pelo critério já implementado: F1 maior sem perder recall total/pequenos
contra o controle; empates não resolvidos conservam controle. Pareto documentado.

Comparação descritiva: mesmas45 imagens externas dos participantes12/30/47,
quatro modelos e cinco controles clássicos, todos reavaliados; antigo round5
serve como controle de reprodução exata. Não escolher por esses resultados.
Dados historicamente expostos, não teste inédito. Vídeos fora do escopo.

Revisão de negativos: até18 propostas dos nove primeiros quadros (um por grupo),
distantes das anotações expandidas e não usadas como negativos conservadores.
Ranking pela margem do controle ajustado no treino; até2 por participante, sem
sobreposição excessiva. São candidatos à revisão, não negativos confirmados.
HTML e JSON pendente com contexto visual e hashes; escolhas humanas ficam
separadas dos originais e não alteram este treinamento.

Destino: resultados/frame-to-frame/blobs_hibrido/round0/batch__UTC/.
Modelos: algoritmos/hibridos/modelos/blobs/round0/batch__UTC/r0cXX/.
Índice próprio: ciclo_recuperacao_aninhada.json. Código arquivado em históricos
de algoritmos/scripts antes de executar; originais e fontes conferidos por hash.

Saídas: plano, estado, cache dos atributos, predições externas e aninhadas,
seleção interna, modelos, comparação por participante, suporte do treino,
revisão de negativos e PDF automático com F1, recall/pequenos, contagens,
variação por participante, limitações e critério de escolha. PDF regenerável
das saídas sem novo treino. Reavaliar caixas salvas, recarregar modelos e
verificar todas as páginas. Encerrar neste round0; próximos rounds exigem análise.
