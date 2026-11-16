# Auditoria da apresentação publicada — 28/10/2026

Escopo: valores, lógica dos gráficos e coerência das explicações. Nenhum detector, treinamento ou seleção foi executado. Site público idêntico ao HTML local após normalização de CRLF/LF.

## Conferências aprovadas

- 21 linhas principais (sete sistemas × três etapas): métricas, cobertura, participantes e aglomerados iguais ao índice original. Precisão, recall, F1 micro e macro recalculados; somas por participante conciliadas.
- Três hashes das fontes iguais aos registrados na apresentação.
- 36 condições dos painéis de pequenos e 12 condições temporais iguais às fontes; F1 recalculado pelas contagens.
- Valores arredondados e cobertura dos seis pares controle/procedimento do round5 conferidos na síntese numérica.
- 15 hashes dos CSVs YOLO íntegros. Soma de TP/FP/FN nos CSVs por quadro reproduz as três etapas (60, 5850, 5910 quadros).
- Lógica de barras: ranking com escala 0–1; cobertura de pequenos com escala 0–20%, explicitamente distinta. Valores e ordenação derivados da métrica selecionada. Mapas usam F1; ausência é apresentada como travessão, não zero.
- Avaliador implementa grupo 0/2, IoU >= 0,50, pareamento exclusivo com prioridade à cardinalidade e depois soma das IoUs. Explicação compatível com código.
- F1 final: YOLO 0,811953; Blobs híbrido 0,782017; Watershed híbrido 0,607763; Watershed clássico 0,577389; Blobs clássico 0,496590; Limiar híbrido 0,453091; Limiar clássico 0,019524.

## Ressalvas da apresentação

1. A explicação do round5 precisa explicitar que a lista de candidatas foi escolhida adaptativamente nos rounds anteriores com os mesmos nove participantes. A validação é aninhada dentro dessa lista, não avaliação independente de todo o processo de pesquisa. Essa ressalva consta em analise/analise_pequenos_round1_5_20261019.md, mas não aparece de modo explícito na apresentação.
2. O título do mapa diz “mapa completo das variantes avaliadas”, porém ele contém cinco condições por família dos painéis finais, não todas as configurações de todos os rounds. A nota abaixo esclarece a limitação; o título deveria refletir o mesmo escopo para evitar leitura enganosa.
3. Os controles atuais não são os máximos retrospectivos históricos. Isso está corretamente explicado. O resultado baixo da limiarização não é erro aritmético e não deve ser substituído pelo máximo final para melhorar o ranking.

## Limites desta auditoria

Conferência numérica e de código, sem refazer detecção ou pareamento de todas as caixas. Os registros anteriores de reavaliação das anotações permanecem como evidência histórica. O intervalo bootstrap foi conferido contra o relatório existente, não recalculado nesta auditoria. Inspeção visual do navegador indisponível (browser.user unavailable); não foi confirmado o desenho renderizado, o hover nem a reprodução dos vídeos nesta sessão. Nenhuma mudança publicada durante esta auditoria.
