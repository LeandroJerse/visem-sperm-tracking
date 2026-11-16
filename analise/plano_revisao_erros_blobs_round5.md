# Revisão humana extensa dos erros do Blobs — round5

Autorizada por Leandro em 06/10/2026, incluindo revisão extensa. Adaptação
delimitada da revisão visual já existente; desenho aprovado na conversa.
Aplicadas as skills protocolo-tcc e brainstorming. Graphiti indisponível;
decisão registrada aqui. Não executar treino, inferência ou alterar anotações.

Pergunta: os falsos positivos correspondem a artefatos, indivíduos não anotados,
caixas inadequadas ou duplicações? Quais perdas persistem nos pequenos?
Não atribuir causa biológica apenas pelo pareamento automático.

Fontes: predições OOF r5c01 (base), r5c07 (RBF HOG/corte1), r5c02 (RBF compacto/
corte0) do batch round5/batch__20261006T133355275814Z. Somente os 133 quadros dos
nove participantes de treino; nenhuma imagem externa/final. Comparar anotações,
chaves dos quadros e critérios, verificar hashes das imagens/anotações antes e
depois. As métricas existentes permanecem inalteradas.

Amostragem diagnóstica estratificada, seed 42, até 468 casos: por participante,
até oito em cada um dos seis estratos (FP base, FP adicional HOG, FP adicional
compacto, FN normal da base, FN pequeno da base, pequeno recuperado por RBF)
e quatro acertos normais de referência. Priorizar pequenos recuperados e
perdidos, depois FP adicionais, perdas normais, FP base e acertos. O mesmo
objeto/quadro não aparece duas vezes quando caixas têm IoU >= 0,5. Percorrer
quadros em rodízio aleatório, até dois casos por quadro/estrato. Registrar
quantidades disponíveis e selecionadas e estratos sem exemplos. Não preencher
cotas ausentes com outros participantes ou mudar a regra após ver as respostas.

Estes estratos são diagnósticos, não amostra aleatória de todos os erros. Há
quadros correlacionados do mesmo vídeo; não tratar casos como indivíduos
biologicamente distintos nem usar proporções da revisão como taxas globais.
Recuperação e erro referem-se às anotações e à regra IoU>=0,5, não à verdade
biológica. Pequenos recuperados têm prioridade e podem também estar nos FN da
base; a seleção evita repetir o caso, com precedência registrada.

Saídas em revisao_erros/ dentro do batch do round5: plano e manifesto por hash,
casos.json, resumo.json, imagens de contexto e index.html. Gerador em
scripts/analise/preparar_revisao_erros_blobs.py; interface em
scripts/analise/templates/revisao_erros_blobs.html. Código arquivado em
scripts/historico/ antes da geração. Não criar novo round ou PDF de resultados
humanos antes das respostas; os PDFs do round5 continuam disponíveis.

Interface: filtros por participante/estrato/pendência, navegação, recorte com
original/anotações/base/RBF HOG/RBF compacto, links para quadros inteiros,
duas respostas independentes (natureza do objeto e problema observado), notas,
identificação do revisor, salvamento local e exportação/importação JSON.
Salvamento local depende do navegador; exportar cópia ao interromper sessão.
Importação deve validar versão, identidade do conjunto e IDs/opções antes de
alterar respostas. Nenhuma decisão é aplicada automaticamente ao treinamento.

Encerramento: seleção e cotas conferidas, somente treino, PNGs decodificados,
links existentes, testes de seleção e validação das respostas, inspeção visual
e teste da interface. A quantificação das causas humanas aguarda Leandro.
