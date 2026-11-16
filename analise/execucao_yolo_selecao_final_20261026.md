# Seleção e vídeos YOLO — execução autorizada em26/10/2026

Autorização: escolher confiança pelo F1 dos indivíduos0/2, gerar vídeos de
seleção e finais, comparar aos clássicos/híbridos, produzir imagens e PDFs.
Nenhum novo treinamento nem ajuste de pesos está autorizado nesta etapa.

Modelo: algoritmos/modernos/yolo/modelos/round0/batch__20261026T190240706779Z/
treino/weights/best.pt, treinamento concluído com78 épocas.

Fluxo já preparado e agora autorizado:
1.60 imagens de seleção, participantes13,29,52,54. Grade de confiança
0,05;0,10;0,15;0,20;0,25;0,30;0,40;0,50;0,60;0,70. Maximizar F1 agregado0/2;
empate prefere proximidade a0,25 e depois menor confiança.
2.5850 quadros dos quatro vídeos de seleção, sem reajustar confiança.
3.Congelar confiança, pesos, contrato/código/versões antes do final.
4.5910 quadros finais, participantes14,24,38,82. Não escolher pelo final.

Inferência1024pixels,NMS IoU0,70,max_det1000. Avaliação exclusiva IoU>=0,50,
mesmo avaliador e rótulos originais dos seis controles congelados. Classe1 não
é alvo; uma previsão sem correspondência0/2 é FP. Subtipo não é previsto.
Controles são as escolhas congeladas do ciclo de pequenos, preservadas por
família/variante. Dados historicamente expostos; maior supervisão do YOLO e
pré-treino externo impedem atribuir diferenças apenas à arquitetura.

Orçamento:60 inferências de imagens,10 avaliações da confiança e11760 inferências
de vídeos;8 MP4 comparativos, galerias e3 relatórios. Reutilizar caixas salvas
para revisão documental/auditoria. Não repetir treino para gerar figuras.

Código de execução já testado em scripts/modernos/yolo/avaliar.py.
Logs em tmp/yolo_selecao_imagens.log, tmp/yolo_selecao_videos.log,
tmp/yolo_final.log. Conferir integridade, métricas, vídeos, todos os PDFs e
índice navegável antes de fechar; atualizar estado_pesquisa.md.

## Execução e verificações

- Imagens: batch__20261026T222159599480Z; confiança0,20, F1=0,6523605.
  60 imagens selecionadas e60 visualizações brutas diagnósticas, preservadas.
- Vídeos de seleção: batch__20261026T222312691507Z;5850 quadros,
  F1=0,6392314;564/5973 ocorrências pequenas localizadas. Confiança mantida.
- Final: batch__20261026T223107667644Z, iniciado somente após congelamento
  dos vídeos de seleção; nenhum ajuste de pesos, confiança ou NMS.
- Auditoria documental ampliada em scripts/analise/yolo_documentacao.py,
  publicação em scripts/analise/yolo_concluir.py. PDFs iniciais preservados;
  revisão lê predições salvas, sem novos treinos ou inferências.
- Revisão independente encontrou dois riscos: aceitar PDF de resumo antigo
  e aceitar controles repetidos. Corrigidos com validação de entradas/gerador
  e conjunto exato das seis trilhas; testes falharam antes das correções.
 15 testes passaram no ambiente YOLO.
- Fontes experimentais congeladas foram copiadas por hash em scripts/historico/
  yolo/ e algoritmos/modernos/yolo/historico/. Originais e pesos preservados.

## Fechamento concluído

Três etapas com status complete_audited; 8 MP4, 248 imagens (60 brutas diagnósticas), 3 PDFs/15 páginas revisadas visualmente e 11760 quadros de vídeo. Todos os links locais estáticos do painel e das seis páginas de lotes/galerias foram conferidos: 31 referências válidas.

F1 final 0,811953 contra 0,782017 do Blobs híbrido. IC95% exploratório da diferença [-0,199929; +0,080612] inclui zero. Nenhuma das 2936 ocorrências pequenas foi localizada no final; não há melhora geral demonstrada. Nos vídeos de seleção, Blobs clássico superou o YOLO. Pesos, confiança 0,20 e NMS preservados após seleção. Nenhum novo treinamento neste fechamento.

[Vídeos, imagens e PDFs](../resultados/modernos/yolo/index.html). Estado de pesquisa e registro do treinamento atualizados para avaliação concluída.
