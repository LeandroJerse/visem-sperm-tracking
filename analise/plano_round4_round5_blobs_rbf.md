# Rounds4 e5: SVM não linear no ramo de recuperação

Autorizado em06/10/2026: continuar atéround5, avançando seleção/vídeos somente
se valer a pena. Mesma família Blobs e ciclo atual, sem alterar originais.

Hipótese: RBF distingue artefatos e indivíduos melhor que linear nos atributos
existentes. Base preservada do round3. Não acrescentar rótulos não revisados.
RBF C=1, gamma=scale, class_weight=balanced; atributos compactos20 versus
HOG+compactos308. Normalização dentro de cada fold. Cortes0/0,5/1 exploram
a margem do RBF; não equivalem a probabilidades. Mesma proposta margem6.

Round4 exploratório: controle sem recuperação; controle preservado linear/HOG
corte1,5; seis alternativas RBF (duas representações x três cortes). LOGO fixo
dos nove participantes (133 quadros), até36 ajustes de pipeline nos folds e
dois completos RBF. Compartilhar ajuste entre cortes; base sempre usa HOG/linear
C=1 e corte1,5. Reproduzir controle e linear do round3. Não selecionar pelo externo.

Round5: confirmação por LOGO aninhado da grade RBF inteira e controle (sete
condições); até135 ajustes reais (45 subconjuntos x três regimes), sem aumentar
a grade após round4. Modelos completos RBF do round4 reutilizados por hashes.
Verificar igualdade dos LOGO finais contra round4. Escolha interna exige F1
maior e recall total/pequenos não inferiores ao controle; empate mantém controle.

Cada round avalia externamente somente escolha interna e controle nos mesmos45
quadros, sem recalibrar. Dados historicamente observados, não teste inédito.
Modelos de todos os RBF completos preservados no round4, composição da escolha
em modelos/blobs/roundN/batch__UTC. Predições OOF de todas as condições salvas,
PDF automático com matriz0/2 e gráficos, galeria de comparações por configuração.
Troca0/2 é TP de localização e erro de classificação, IoU>=0,50 exclusivo.

Limite para avançar a seleção/vídeos: escolha diferente do controle que satisfaça
o critério interno, regra aninhada também não inferior em F1/recall/pequenos e
painel externo sem regressão nessas três medidas. Essa checagem é uma porta de
avanço, não seleção de outros parâmetros pelo externo. Registrar quando não
passar. Se passar, seguir vídeos de seleção -> congelamento -> vídeos finais,
mantendo MP4 visualizável e sem usar final para novos ajustes. Não promover
por desempenho isolado nem substituir antigos automaticamente.

Custos de predição do RBF podem ser maiores. Não chamar tempo concorrente de
benchmark. Cache de escores por modelo/amostra somente nesta execução, testado
contra inferência original; não misturar folds. Preservar código/fontes por hash.
