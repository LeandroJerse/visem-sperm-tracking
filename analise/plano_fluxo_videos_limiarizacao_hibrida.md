# Limiarização híbrida: seleção em imagens e vídeos

Fluxo autorizado pelo pesquisador em 05/10/2026, incluindo vídeos assistíveis.
As configurações foram congeladas antes de consultar resultados de seleção.
Este documento resume o desenho; os planos JSON dos batches são a fonte executável.

1. Comparar as 36 configurações distintas registradas em round0–round5 nos 60
   JPEGs clássicos de seleção (vídeos 13, 29, 52 e 54, quadros 0 a 1400, passo 100).
2. Ajustar cada configuração apenas nos mesmos 133 quadros de nove participantes
   de treino. Não incluir imagens de seleção, painel exploratório ou vídeos finais.
3. Escolher cinco candidatas por F1 agregado de indivíduos. Empate na quinta
   posição interrompe a promoção automática; não desempatar por ID.
4. Executar as cinco nos vídeos completos de seleção: 5.850 quadros por modelo,
   29.250 avaliações e 20 MP4s. Parâmetros e modelos permanecem congelados.
5. Após conferir a seleção em vídeos, levar as mesmas cinco aos vídeos finais
   14, 24, 38 e 82: 5.910 quadros por modelo, 29.550 avaliações e 20 MP4s.
   O ranking final é descritivo; nenhum parâmetro é ajustado por esses resultados.

Critério preservado: classes 0/2 juntas, IoU >= 0,50, pareamento exclusivo,
contagens somadas antes do F1, pequenos e classificação separados. Dados
historicamente expostos; a separação atual não elimina exposição anterior.

Mídia: H.264/yuv420p em MP4 com faststart, FPS original, painel de 1280x584.
Anotações à esquerda e detecções à direita, identificação do modelo e contagens.
Galeria assistir.html por etapa. Decodificar integralmente cada exportação e
conferir quantidade de quadros, dimensões e FPS. Usar FFmpeg empacotado em
imageio-ffmpeg 0.6.0 no ambiente do projeto; teste sintético de gravação passou.

Preservar o método de alinhamento dos clássicos: cinco referências JPEG por
vídeo, MAE contra todos os quadros, índice esperado como mínimo único. Falhas de
anotação, hash, alinhamento ou mídia interrompem a etapa. Nenhuma origem é alterada.
Caches compartilham apenas propostas/atributos para a mesma configuração e imagem;
conferir equivalência com a inferência independente em cada configuração/vídeo.

Código de inferência permanece em algoritmos/hibridos. Orquestração em
scripts/hibridos/fluxo_limiarizacao.py. Modelos em
algoritmos/hibridos/modelos/limiarizacao/selecao/<batch>/<id>/.
Resultados em resultados/frame-to-frame/limiarizacao_hibrido/selecao/ e
resultados/videos/limiarizacao_hibrido/{selecao,final}/, com batches internos.
Cada etapa gera PDF por código, além de predições, planos, resumos e conferências.
