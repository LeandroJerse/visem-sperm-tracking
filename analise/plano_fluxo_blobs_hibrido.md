# Blobs híbrido: rounds restantes e vídeos

Autorização: concluir todas as etapas até seleção e vídeos finais.

Round2: controle da rodada1 e áreas mínimas 8, 16 e 24 pixels². Round3: controle e contrastes compact/linear C1, compact/RBF C1 e C10, HOG/linear C1 e HOG/RBF C1. Round4: controle e deslocamentos de corte -0,75, -0,50, -0,25, +0,25, +0,50 e +0,75. Round5: reprodução exata da escolha, sem busca.

Seleção interna: F1 de indivíduos agregado OOF, dois folds por participante, controle preservado em empate. Treino nos 133 quadros de nove participantes. Painel externo de 45 quadros apenas descritivo. Não ampliar busca pelos resultados externos. Normalização ajustada dentro de cada fold. SVMs com suporte de classe única usam o fallback já existente; isso será relatado.

Seleção em imagens: configurações distintas já ensaiadas, nas mesmas 60 imagens clássicas dos participantes 13,29,52,54. Cinco maiores F1 seguem; empate no limite interrompe promoção para decisão explícita. Vídeos de seleção completos dos mesmos quatro participantes. Congelar o primeiro lugar (ou os empatados) antes de abrir vídeos finais 14,24,38,82; as mesmas cinco configurações seguem sem retreino. Ranking final somente descritivo.

Avaliação: classes 0/2 agrupadas, IoU >= 0,50, pareamento exclusivo; somar TP/FP/FN antes de precisão, recall e F1. Pequenos e aglomerados separados. Dados historicamente observados, não teste inédito. Quadros vizinhos não são amostras independentes.

Saídas: algoritmos e modelos em algoritmos/hibridos, executores e relatórios em scripts; resultados em round2 a round5, seleção em imagens e vídeos/selecao e vídeos/final. Fontes arquivadas fora de resultados. PDF com gráficos por etapa; MP4 H264 com anotações e detecções lado a lado, FPS original, galeria assistir.html. Conferir alinhamento antes da detecção, decodificação integral de cada MP4, hashes, métricas serializadas e todas as páginas dos PDFs.
