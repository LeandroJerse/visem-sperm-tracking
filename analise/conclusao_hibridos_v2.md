# Híbridos v2 — conclusão de round0 a round5

Concluído em 04/10/2026. Código novo em `algoritmos/hibridos/`; executores em
`scripts/hibridos/`; resultados em `resultados/frame-to-frame/hibridos_v2/`.
Os dados, clássicos e híbrido anterior foram preservados.

## Resultado principal

A fusão dos três híbridos, com concordância de pelo menos dois métodos,
atingiu F1 de indivíduos **0,698341**, contra **0,679389** de blobs clássico
s082 no mesmo painel: **+1,895 ponto percentual**. Foram 18 acertos adicionais
e duas falsas detecções a menos. Isso é melhora observada no desenvolvimento,
não demonstração de superioridade estatística ou de generalização.

| Modelo congelado | TP | FP | FN | Precisão | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Melhor clássico no painel: blobs s082 | 445 | 232 | 188 | 0,657311 | 0,703002 | 0,679389 |
| Limiarização + SVM | 456 | 328 | 177 | 0,581633 | 0,720379 | 0,643613 |
| Blobs + SVM | 414 | 258 | 219 | 0,616071 | 0,654028 | 0,634483 |
| Watershed + SVM | 388 | 307 | 245 | 0,558273 | 0,612954 | 0,584337 |
| Fusão dos três híbridos | 463 | 230 | 170 | 0,668110 | 0,731438 | 0,698341 |

Limiarização e watershed híbridos superaram seus próprios melhores clássicos
no painel (0,434174 e 0,5650, respectivamente; precisão completa nos JSONs).
**Blobs híbrido isolado ficou abaixo do melhor blobs clássico.** Não existe
evidência de que todos os híbridos sejam melhores individualmente.

O painel contém 633 ocorrências de indivíduos, incluindo 41 pequenos, em
45 quadros de três participantes. São ocorrências em quadros, não indivíduos
únicos rastreados.

## Limitação decisiva: indivíduos pequenos

A fusão localizou **0/41 pequenos**; a limiarização híbrida localizou 2/41;
blobs e watershed híbridos, 0/41. O ganho agregado vem dos indivíduos normais.
O objetivo de uma melhora ampla para todos os indivíduos ainda não está
resolvido. A regra de concordância pode descartar objetos que apenas um
gerador encontra; os relatórios mostram isso separadamente.

Também permanecem 170 indivíduos perdidos e 230 falsas detecções na fusão.
Não se deve tratar o detector como solução concluída para uso científico sem
revisar essas limitações e executar uma avaliação posterior apropriada.

## O que cada rodada testou

1. **round0:** 15 referências clássicas no mesmo painel; distribuição e
   auditoria de negativos. Estruturas não anotadas impediram tratar todo
   candidato sem par como fundo.
2. **round1:** cinco geradores por família, SVM linear inicial e cortes
   definidos no treino. Comparação de Otsu, limiar local, correção de fundo,
   Sauvola, LoG/DoG, sementes locais e controles históricos, conforme a família.
3. **round2:** 14 configurações de SVM/descritores por família, quatro cortes
   de aceitação e dois folds fixos de participantes. Limiarização escolheu
   HOG + RBF; blobs e watershed, atributos compactos + SVM linear.
4. **round3:** 72, 133 e 264 quadros de treino; os mesmos 133 quadros de
   avaliação interna e os mesmos 45 externos. A limiarização escolheu 264,
   blobs 72 e watershed 133, pelo critério interno. Mineração conservadora
   foi executada, mas encontrou zero negativos difíceis admissíveis; não
   inventamos rótulos para forçar uma diferença.
5. **round4:** sem rejeição, sem HOG e seis regras de fusão. O conjunto
   compacto ainda contém intensidade/contraste: é uma ablação de HOG,
   não de toda a aparência. A fusão escolhida pelo treino exige dois métodos,
   concordância geométrica IoU >= 0,30 e supressão de duplicatas em IoU 0,30.
   **A avaliação continua em IoU >= 0,50.**
6. **round5:** modelos e fusão congelados; reprodução de caixas, classes,
   margens dos modelos e avaliações em todos os 45 quadros, sem novos ajustes.

Blobs e watershed conservaram seus geradores clássicos de controle porque
as propostas novas não os superaram pelo critério interno. São híbridos pela
rejeição/classificação supervisionada; não foram renomeados como melhorias
de segmentação que os resultados não sustentam.

## Treinamento, estatística e exposição

Treino: participantes 11,15,19,21,22,23,35,36,60. Painel: 12,30,47.
Seleção e final históricos ficaram fora dos ajustes. Quadros sem anotações
foram excluídos, não utilizados como fundo. Negativos são regiões homogêneas
afastadas das anotações; a auditoria não certifica ausência biológica.

Parâmetros, tamanho de treino e fusão foram escolhidos por detecção fora do
fold nos participantes de treino. A normalização pertence ao Pipeline de
cada fold. A inspeção repetida dos resultados e o histórico anterior tornam
este ciclo desenvolvimento, não teste independente.

O intervalo exploratório pareado por participante para o ganho da fusão foi
**−3,30 a +5,76 pontos percentuais**. Retirar o participante 12 inverte o ganho
para −2,77 pontos. Com apenas três participantes e busca de configurações,
não há suporte para afirmar superioridade estatística.

## Validação e entregas

- 64 testes passaram, incluindo avaliadores existentes e 15 testes novos.
- 2.880 avaliações do painel foram recalculadas com o avaliador histórico.
- 618 arquivos originais e 18 caches de atributos tiveram integridade conferida.
- Seis PDFs, totalizando 43 páginas, foram renderizados e inspecionados.
- Revisão independente corrigiu OOF indevidamente herdado numa ablação e
  tempo de fusão inicialmente omitido. As correções não mudaram detecções;
  backup e registro estão em round4/revisao_relatorio/.
- PDFs anteriores à revisão visual/diagnóstica estão em revisoes_pdf/;
  relatorio.pdf e relatorio_pdf.json são a versão atual de cada round.

Os artefatos de execução registram a execução inicial; a conferência final
consolidada está em `hibridos_v2/verification.json`. Os relatórios revisados
têm sua própria proveniência em `relatorio_pdf.json`.

Modelos individuais: `round5/limiarizacao/model.joblib`,
`round5/blobs/model.joblib`, `round5/watershed/model.joblib`.
Receita da fusão: `round5/fusao/fusion.json`, com hashes dos três modelos.
Uso documentado em [scripts/hibridos/README.md](../scripts/hibridos/README.md).

Os rounds solicitados estão concluídos. O próximo problema científico é
recuperar cabeças pequenas e obter negativos estruturados confiáveis, antes
de alegar uma melhora grande e generalizável para indivíduos.
