# Híbridos v2 — plano de implementação

> Execução: superpowers:executing-plans, nesta sessão. Autorização integral do pesquisador em 04/10/2026; sem novas aprovações de rotina, commits ou alterações nos originais.

**Objetivo:** completar limiarização, blobs e watershed híbridos, round0–round5, com avaliação de indivíduos e PDFs.
**Arquitetura:** adaptadores dos clássicos preservados; propostas aprimoradas e descritores compartilhados; SVM de rejeição e classificação por método; executor com cache verificável e relatórios separados do detector.
**Stack:** Python do .venv, OpenCV, scipy, scikit-image, scikit-learn, ReportLab e matplotlib.
**Especificação:** [proposta aprovada](proposta_hibridos_v2.md).

## Restrições globais

- Classes 0/2 agrupadas, IoU >= 0,50, avaliador histórico, agregação de contagens.
- Treino: 11,15,19,21,22,23,35,36,60. Desenvolvimento: 12,30,47.
- Seleção/final fora dos ajustes. Resultados de desenvolvimento não são teste inédito.
- Pastas round0, round1, round2, round3, round4, round5 sob hibridos_v2.
- Preservar alterações anteriores e caches legados; arquivos novos ficam em hibridos.

## Foco da revisão

1. Não transformar candidato ambíguo ou imagem sem anotação em negativo.
2. Não misturar participantes nem aprender normalização antes dos folds.
3. Não perder pequenos silenciosamente por filtro de tamanho ou supressão.
4. Não carregar cache/modelo incompatível com fonte, parâmetros ou atributos.
5. Não confundir F1 de candidatos com detecção ou versões finais com dados inéditos.

## Tarefa 1 — contratos, referências e round0

Arquivos: algoritmos/hibridos/proposals.py; scripts/hibridos/experiment.py;
scripts/testes/test_hibridos_v2.py.
Interface: generate(image, config) -> caixas Nx4 (x,y,w,h); classic(image,family,item) -> ResultadoDeteccao.

- [x] Escrever e executar testes de imagem vazia, entrada intacta e caixas dentro dos limites.
- [x] Implementar adaptadores das cinco referências de cada clássico.
- [x] Congelar as 178 imagens existentes e hashes; gerar diagnóstico de escalas no treino.
- [x] Avaliar as 15 referências nos mesmos 45 quadros e auditar recortes negativos do treino.
- [x] Publicar round0 com distribuição, referência e inspeções.

Comando de verificação: `.\.venv\Scripts\python.exe -m unittest scripts.testes.test_hibridos_v2 -v`.
Resultado esperado: testes passam após implementação; nenhuma escrita na base.

## Tarefa 2 — candidatos e descritores

Arquivos: algoritmos/hibridos/proposals.py, features.py, learning.py.
Interfaces: describe(image, boxes) -> matriz finita; assign(boxes,annotations) -> rótulos com -1 para ignorar.

- [x] Testar caixas vazias, bordas, sobreposição ambígua, classe pequena e isolamento dos folds.
- [x] Implementar limiar local/fundo, LoG/DoG e watershed de máximos locais.
- [x] Comparar no round1 até seis configurações por família: controles e propostas com parâmetros explícitos.
- [x] Selecionar a configuração por detecção fora do fold de treino; reportar validação somente depois.

## Tarefa 3 — SVM e round2

Arquivos: algoritmos/hibridos/learning.py; scripts/hibridos/experiment.py.
Interface: fit(records, options) -> modelo com configurações/atributos/participantes;
predict(image, model) -> caixas, classes e margens.

- [x] Testar rejeição de fundo, pipeline por fold e incompatibilidade de modelo.
- [x] Testar SVM linear C=0.1,1,10 e RBF C=1,10, gamma=scale,0.01.
- [x] Comparar geometria/aparência compacta e HOG; cortes de aceitação -0.5,0,0.5,1 em predições fora do fold.
- [x] Guardar modelo e predições, avaliar pipeline completo no round2.

## Tarefa 4 — rounds3 e 4

- [x] Comparar subconjuntos aninhados de treino e mineração de negativos difíceis, apenas dentro dos folds.
- [x] Manter o mesmo conjunto de validação e conferir curvas de aprendizado.
- [x] Testar ablações sem rejeição e sem HOG (atributos compactos ainda incluem aparência).
- [x] Comparar fusão e supressão de duplicatas contra cada método isolado, sem presumir ganho.
- [x] Registrar decisão, TP/FP/FN e custo de cada comparação.

## Tarefa 5 — round5, PDF e validação final

Arquivos: analise/relatorio_hibridos_v2.py; scripts/hibridos/predict.py; scripts/hibridos/README.md.

- [x] Congelar finalistas, verificar equivalência após salvar/carregar, conferir fontes e avaliação por quadro.
- [x] Gerar PDFs das seis rodadas a partir dos JSONs, com barras, mapas por vídeo, curvas e inspeções.
- [x] Renderizar os PDFs e inspecionar páginas; não criar gráficos com valores ilustrativos.
- [x] Executar regressões relevantes e revisão independente do código novo.
- [x] Documentar comandos de inferência, resultados, ganhos/perdas e limitações.

## Registro de execução

- Início: proposta aprovada. Nenhum experimento v2 executado ainda.
- Decisão: trabalhar na árvore atual, preservando alterações existentes; os dados e módulos legados locais necessários não estão todos versionados. Novos módulos e novo diretório de resultados isolam o experimento sem copiar bases.
- Decisão: a autorização explícita de prosseguir até o fim substitui os pedidos intermediários de revisão das skills. Sem commits automáticos.
- Tarefa 1: 15 referências executadas nos mesmos 45 quadros; melhor F1 clássico 0,679389 (blobs s082; valores exatos nos JSONs). PDF round0 criado e primeira página renderizada/inspecionada.
- Tarefas 2/3: dez testes novos observados falhar por módulos ausentes e passar após implementação (propostas, rótulos, folds, rejeição, estatística). Round1 em execução.
- Decisão: auditoria visual de 64 propostas sem par mostrou estruturas não anotadas; excluí-las dos negativos. Auditoria complementar de 45 regiões homogêneas nos nove participantes sustenta apenas uma política conservadora de negativos; não certifica ausência biológica. Não minerar estruturas duvidosas como falsos positivos rotulados.
- Decisão: compartilhamento de cache somente por hashes de entrada, parâmetros e código; extração antecipada interrompida para evitar dois processos escrevendo a mesma chave. O executor sequencial conclui as chaves restantes.
- Tarefas 1–5 concluídas: round0–round5, modelos individuais e fusão congelada, seis PDFs gerados e visualmente conferidos.
- Curvas de aprendizado: avaliação interna fixada nos mesmos 133 quadros para os três tamanhos de treino; teste específico impede a mudança silenciosa do denominador.
- Revisão independente: dois P2 de relatório corrigidos com testes RED→GREEN; revisão posterior sem bloqueadores. Os resultados das detecções não mudaram.
- Verificação final: 64 testes passaram, 2.880 avaliações recalculadas, 618 arquivos originais e 18 caches íntegros. Relatórios: 43 páginas renderizadas e conferidas.
- Melhor resultado observado: fusão F1 0,698341 versus 0,679389 do melhor clássico; ganho modesto, sem superioridade estatística demonstrada e sem recuperação de pequenos na fusão. Ver conclusao_hibridos_v2.md.
