# Round3: preservar o controle ao recuperar indivíduos

Autorização em06/10/2026: continuar testes priorizando classes0/2. Troca0/2
continua TP de localização e erro de classificação separado, IoU>=0,50.

Motivação nos OOF do round2: recuperação corte0 perdeu42 indivíduos encontrados
pelo controle e acrescentou204; corte3 perdeu41 e acrescentou89; corte6 perdeu28
e acrescentou38. Essas diferenças incluem treino e supressão; não atribuir
causa isolada sem o contraste. O SVM de recuperação também altera a aceitação
das propostas da base. Hipótese: preservar todas as detecções da base evita
regressão de localização e permite avaliar apenas o valor das novas propostas.

Grade fixa: r3c01 controle; r3c02-04 recuperação conjunta atual nos cortes1,5/3/6;
r3c05-07 preservação da base nos mesmos cortes. Na preservação, usar inferência
do controle original; ramo adicional usa somente propostas de origem1 e classes
previstas0/2, SVM de recuperação sem mineração. Suprimir adicionais com IoU>0,5
contra qualquer detecção da base; nunca remover nem relabelar a base. NMS entre
adicionais permanece0,5. Não há combinação entre famílias: apenas Blobs.

Reutilizar atributos conferidos no round2, verificar hashes dos arquivos e
dados atuais. LOGO aninhado dos mesmos133 quadros/nove participantes; até90
ajustes reais (45 subconjuntos para controle e recuperação), compartilhados
entre cortes e estratégias. Nenhuma mineração ou busca de outros parâmetros.
Escolha interna mantém critério F1 maior sem perder recall total/pequenos;
empates mantêm controle. Não há mudança de métrica para esconder erros0/2.

45 quadros externos historicamente expostos avaliados após seleção interna,
para a escolha e controle. Os clássicos são referências previamente calculadas.
Modelos completos reutilizados com hashes e salvos como nova composição em
algoritmos/hibridos/modelos/blobs/round3. Sem promoção automática ou vídeos.

Salvar OOF das sete condições e regra aninhada; validar métricas dos JSON e
presença exata das caixas/classes/escores base na estratégia preservada. Testes
de erro0/2, grupos, duplicatas, vazios e não mutação. Controle e estratégias
conjuntas devem reproduzir round2. PDF automático com F1, recall, pequenos,
matriz0/2, variação por participante; imagens no padrão dos clássicos.

Resultados exploratórios: exposição e seleção histórica permanecem. Critério
de localização não exige classe0/2 correta; matriz registra os erros originais.
