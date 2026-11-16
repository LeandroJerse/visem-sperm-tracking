# Blobs híbrido: análise dos rounds2–5

Round2 escolheu área mínima16: F1 OOF0,584333; externo0,645306. Round3 escolheu HOG308 + linear C1: OOF0,600227; externo0,656558. Round4 escolheu corte1,5: OOF0,607737; externo0,668213. Round5 reproduziu integralmente as caixas e classes do round4 nos45 quadros. Os valores exatos estão nos resumos; escolhas exclusivamente OOF.

O painel externo não apresenta melhoria uniforme. Frente ao round1, round5 aumenta ligeiramente F1, mas reduz TP443→432 e FP253→228; FN190→201. Portanto, o ganho agregado é principalmente redução de falsos positivos, não aumento do encontro de indivíduos. O clássico s082 permanece superior em F1(0,679389) neste painel. Pequenos:0/41 externos e2/93 OOF. Não há evidência de resolução desse gargalo.

O conjunto ajustado do round5 possui1890 propostas normais,0 aglomerados,2 pequenos e5167 negativos. Isso não corresponde a indivíduos distintos. Duas etapas aprendidas: aceitação objeto/fundo e classificação. Onde o fold contém somente uma classe positiva, a classificação usa DummyClassifier constante, não SVM multiclasses. Classes ausentes não são aprendidas. Acurácia condicional elevada não compensa indivíduos perdidos.

18 condições nos rounds2–5,2394 avaliações OOF,180 avaliações externas; cada saída serializada reavaliada e cada modelo recarregado reproduziu as45 predições externas. Quatro PDFs de quatro páginas inspecionados. Não houve nova alteração do algoritmo de inferência, apenas exploração delimitada de parâmetros e atributos.

Próxima etapa já autorizada: seleção dos30 candidatos distintos em60 imagens; top5 nos vídeos de seleção e, congelados, nos finais. Comparação final deve distinguir escolha prévia do melhor resultado descritivo posterior.
