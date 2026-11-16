# Limiarização híbrida — conclusão dos rounds1–5

Executado e conferido em 05/10/2026, dentro da sequência autorizada. Estado: experimentos concluídos; não significa algoritmo aceito pelo pesquisador ou validado em teste inédito. Blobs e watershed permanecem no round0.

## Evolução

| Round | F1 treino OOF | F1 painel externo | TP externo | FP externo | Pequenos externos |
|---|---:|---:|---:|---:|---:|
| round0 | 0,431539 | 0,577859 | 475 | 536 | 6/41 |
| round1 | 0.441571 | 0.528857 | 449 | 616 | 6/41 |
| round2 | 0.491357 | 0.571247 | 449 | 490 | 6/41 |
| round3 | 0.522091 | 0.646109 | 440 | 289 | 6/41 |
| round4 | 0.522091 | 0.646109 | 440 | 289 | 6/41 |
| round5 | 0.522091 | 0.646109 | 440 | 289 | 6/41 |

## O que mudou e o que não melhorou

Round1 selecionou margem 2 em vez de 3 pixels pelo F1 OOF. O painel externo piorou, e a escolha não foi revertida por isso. Round2 selecionou área mínima 24 e reduziu FP. Round3 selecionou atributos compactos e SVM RBF C=10; HOG não venceu. Round4 manteve corte 1,0; os sete deslocamentos não superaram o controle. Round5 refez o ajuste e reproduziu as caixas/classes do round4.

O F1 externo passou de 0,577859 para 0,646109 (+6,82 pontos percentuais). Frente ao melhor clássico de limiarização (s099/s101, 0,434174), a diferença foi +21,19 pontos. Ainda fica abaixo do melhor blobs clássico deste painel (0,679389).

**Isso não significa encontrar mais indivíduos que o round0.** O número de acertos externos caiu de 475 para 440 (−35); os falsos positivos caíram de 536 para 289 (−247). Recall: 0,7504 para 0,6951; precisão: 0,4698 para 0,6036. A melhoria de F1 veio principalmente da redução de falsos positivos.

**Pequenos continuam sendo a limitação principal.** No painel externo ficaram em 6/41. No treino OOF, o RBF escolhido localizou 0/93, contra 25/93 no round0. A cobertura intermediária do gerador ficou em 31/93: parte das perdas ocorre antes do SVM, e parte na aceitação/classificação/pareamento. Não promover este resultado como solução satisfatória para pequenos.

No round3, RBF C=1 e C=10 diferiram por apenas um FP OOF (F1 0,521995 versus 0,522091). A diferença é pequena e não demonstra robustez da escolha. C=10 segue o critério predefinido, não uma alegação de superioridade estatística.

## Método e incerteza

133 quadros de nove participantes para treino; dois folds agrupados fixos. StandardScaler aprende apenas no treino do fold. Seleção pelo F1 de indivíduos OOF; controle anterior em primeiro lugar nos empates. Somente o escolhido é comparado nos mesmos 45 quadros dos participantes 12, 30 e 47. Os resultados externos não escolhem parâmetros das próximas rodadas. Nenhum vídeo final foi usado.

A seleção foi sequencial e limitada às grades registradas; não garante ótimo global. Reutilização adaptativa dos folds torna o F1 OOF otimista. Os dados externos também já eram conhecidos historicamente; não são teste inédito.

A auditoria enumerou 27 reamostragens pareadas de três participantes. Para round5 menos s099, o intervalo percentil descritivo de 95% do delta de F1 foi [0,0733; 0,2927]. Com apenas três participantes e exposição prévia, não é prova de significância nem de generalização.

## Relatórios e modelos

- **round1**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round1/batch__20261005T194313302364Z/relatorio.pdf), [resultados](../resultados/frame-to-frame/limiarizacao_hibrido/round1/batch__20261005T194313302364Z/resumo.json), [modelo](../algoritmos/hibridos/modelos/limiarizacao/round1/batch__20261005T194313302364Z/model.json).
- **round2**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round2/batch__20261005T194459250605Z/relatorio.pdf), [resultados](../resultados/frame-to-frame/limiarizacao_hibrido/round2/batch__20261005T194459250605Z/resumo.json), [modelo](../algoritmos/hibridos/modelos/limiarizacao/round2/batch__20261005T194459250605Z/model.json).
- **round3**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round3/batch__20261005T194647885622Z/relatorio.pdf), [resultados](../resultados/frame-to-frame/limiarizacao_hibrido/round3/batch__20261005T194647885622Z/resumo.json), [modelo](../algoritmos/hibridos/modelos/limiarizacao/round3/batch__20261005T194647885622Z/model.json).
- **round4**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round4/batch__20261005T194702272730Z/relatorio.pdf), [resultados](../resultados/frame-to-frame/limiarizacao_hibrido/round4/batch__20261005T194702272730Z/resumo.json), [modelo](../algoritmos/hibridos/modelos/limiarizacao/round4/batch__20261005T194702272730Z/model.json).
- **round5**: [PDF](../resultados/frame-to-frame/limiarizacao_hibrido/round5/batch__20261005T194712999994Z/relatorio.pdf), [resultados](../resultados/frame-to-frame/limiarizacao_hibrido/round5/batch__20261005T194712999994Z/resumo.json), [modelo](../algoritmos/hibridos/modelos/limiarizacao/round5/batch__20261005T194712999994Z/model.json).

Cada PDF contém F1 de todas as configurações no treino OOF (página 1), comparação externa (página 2), pequenos/participantes/configurações (página 3) e método/limitações (página 4). Valores OOF e externos não devem ser confundidos.

## Conferências

- 28 testes de planejamento, arquitetura, folds e métricas passaram.
- 29 condições avaliadas, incluindo controles e congelamento; 3.857 avaliações OOF e 225 externas reavaliadas a partir das caixas salvas.
- 225 predições externas reproduzidas após recarregar modelos; round5 idêntico ao round4.
- 356 arquivos de origem com hashes preservados; código dos algoritmos não foi modificado nesta sequência.
- Cinco PDFs de quatro páginas: 20 páginas renderizadas e inspecionadas.
- Revisão de paginação preservou PDFs originais como relatorio_layout1.pdf; revisao_relatorio.json registra os hashes. O gerador anterior foi preservado em analise/historico_hibridos; nenhuma métrica foi alterada.

## Situação e próxima decisão

A sequência delimitada está encerrada; não foi iniciado round6 nem rodada de blobs/watershed. O modelo é o selecionado pelo F1 combinado, com perda relevante de recall e de pequenos no treino. Para avançar no objetivo de encontrar indivíduos, o próximo desenho deve avaliar propostas pequenas e aceitação por escala, discutir o compromisso F1/recall e testar esses contrastes apenas no treino. Não alteramos silenciosamente a métrica ou impusemos um piso de recall.

[Plano e comandos](plano_rounds_limiarizacao_hibrida.md). [Auditoria](verificacao_rounds_limiarizacao_hibrida.json).
