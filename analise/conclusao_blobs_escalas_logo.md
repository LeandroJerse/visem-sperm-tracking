# Blobs — novo ciclo concluído até round5

Escopo autorizado: implementar e testar novas abordagens do Blobs até os mesmos
rounds 0–5, preservando o ciclo anterior para comparação. Todos os seis rounds
foram executados; a substituição do algoritmo anterior **não foi demonstrada**.
Nenhum resultado antigo nem original foi apagado. Não foram produzidos vídeos
novos nem executada a seleção externa de configurações neste ciclo.

[Comparação visual e PDFs antigos/novos](../resultados/frame-to-frame/blobs_hibrido/comparacao_escalas_logo.html).
[Índice dos batches](../resultados/frame-to-frame/blobs_hibrido/ciclo_escalas_logo.json).

## Resultado no mesmo painel externo

45 imagens dos participantes 12, 30 e 47, com 633 indivíduos anotados, dos quais
41 pequenos. Métrica: classes 0 e 2 reunidas, IoU >= 0,50, pareamento exclusivo
que maximiza o número de pares e depois a soma de IoUs. TP/FP/FN são somados
antes das métricas. Aglomerados são avaliados separadamente.

| Modelo | F1 | Precisão | Recall | TP | FP | FN | Pequenos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Novo round5 | 0,677419 | 0,632011 | 0,729858 | 462 | 269 | 171 | 0/41 |
| Anterior round5 | 0,668213 | 0,654545 | 0,682464 | 432 | 228 | 201 | 0/41 |
| Anterior s004, escolhido na seleção | 0,628701 | 0,605263 | 0,654028 | 414 | 270 | 219 | 0/41 |
| Clássico s082 | 0,679389 | 0,657312 | 0,703002 | 445 | 232 | 188 | 0/41 |

O novo ciclo supera o round5 anterior em 0,009206 de F1 e encontra 30 indivíduos
a mais, ao custo de 41 FP adicionais. Comparado ao s082, encontra 17 indivíduos
a mais, mas gera 37 FP adicionais; o F1 permanece 0,001970 abaixo do clássico.
Não é uma demonstração de ganho significativo nem de superioridade em vídeos.
O critério aprovado exige F1 maior sem redução de recall total ou de pequenos
frente aos controles. Falha frente aos clássicos s082 e s084 neste painel.

| Round | F1 externo anterior | F1 externo novo | F1 OOF novo | Condições |
|---|---:|---:|---:|---:|
| round0 | 0,626798 | 0,093282 | 0,113997 | 3 |
| round1 | 0,666667 | 0,548368 | 0,426596 | 27 |
| round2 | 0,645306 | 0,603279 | 0,512393 | 6 |
| round3 | 0,656558 | 0,612732 | 0,525551 | 6 |
| round4 | 0,668213 | 0,677419 | 0,601470 | 5 |
| round5 | 0,668213 | 0,677419 | 0,601470 | 1 |

São 48 avaliações de condições, incluindo controles repetidos e reprodução,
não 48 configurações únicas. O round5 repetiu os nove ajustes de fold e o ajuste
final; caixas e classes OOF/externas reproduziram exatamente o round4.

## Desenho e treinamento

- 133 quadros de nove participantes de treino. Leave-One-Group-Out: treinar em
  oito participantes e validar no nono, repetindo nove vezes. Cada quadro tem
  uma predição fora do próprio fold. O painel externo não participa dos ajustes.
- StandardScaler aprendido dentro de cada fold, em pipeline com o SVM;
  class_weight=balanced. Primeiro SVM aceita/rejeita a proposta; segundo estágio
  classifica positivos. Quando o treino de um fold contém uma única classe
  positiva, usa DummyClassifier explícito, não um SVM multiclasses fictício.
- Positivos rotulados por sobreposição com anotações. Propostas ambíguas são
  excluídas. Negativos são regiões homogêneas distantes das anotações, com
  amostragem determinística. Essa política não transforma toda região não
  anotada em fundo biológico e pode sub-representar negativos difíceis.
- Testados SimpleBlob, DoG e LoG separadamente; escala/margem, polaridade,
  pré-processamento, sensibilidade, atributos, kernel/C e corte de aceitação.
  A escolha em cada round usa F1 agregado de indivíduos OOF. Elegibilidade para
  substituir o anterior é uma verificação adicional; não é imposta a cada passo.
- Configuração final: SimpleBlob claro, sem pré-processamento, escala 1,
  margem 6 px, repetibilidade 3, HOG (308 atributos incluindo os compactos),
  SVM linear C=1, corte 1,5 e NMS IoU 0,5. Limite experimental de 192 propostas
  por imagem; não descartou propostas nesta configuração final.

O controle s004 foi reavaliado com nove folds: F1 OOF 0,483787, contra 0,601470
do novo. Os OOF históricos usavam dois folds: seus valores não devem ser
comparados diretamente como se o desenho fosse idêntico. A tabela entre rounds
usa o mesmo painel externo para garantir a comparação descritiva.

A busca reutiliza adaptativamente os folds; não é CV aninhada. Os dados de treino
e os externos já foram observados historicamente. Os três participantes externos
são poucos para uma alegação forte de generalização. A seleção de condições
usou OOF; os vídeos finais anteriores não foram lidos para escolher as condições.

## Por que a melhora ainda é insuficiente

O ajuste das margens resolveu parte do erro de tamanho das caixas. DoG/LoG
colocavam centros dentro de 75/93 caixas de pequenos no round0, mas quase nunca
atingiam IoU 0,50. A emenda documentada do round1 testou geometria nos três
geradores; a primeira tentativa parcial foi preservada e identificada como
interrompida, sem alterar silenciosamente o plano original.

A configuração final oferece propostas adequadas para apenas 7/93 pequenos no
treino; o corte do SVM reduz a detecção OOF para 6/93. As sete propostas positivas
de pequeno do ajuste final vêm do participante 35: ao excluí-lo no fold, o
classificador não dispõe dessa classe no treino. Há 2.418 propostas positivas
normais, 7 pequenas, zero de aglomerados e 5.126 negativas no ajuste completo.
Esses números são propostas, não indivíduos únicos. Aglomerados têm F1 externo
zero. A acurácia condicional de classificação dos pares não compensa FP/FN.

No round2, a variante escura localizou 76/93 pequenos OOF, porém gerou 14.247 FP,
encontrou apenas 663 indivíduos no total e teve F1 0,074182. É evidência para
uma hipótese futura sobre geração seletiva de propostas, não uma solução pronta.
Não houve fusão automática nem mudança da métrica para favorecer essa variante.

No round4, aumentar o corte de 0 para 1,5 reduziu FP OOF de 3.325 para 2.076,
mas também reduziu TP de 2.242 para 2.168 e pequenos de 7 para 6. No painel
externo específico, manteve os 462 TP e reduziu FP de 413 para 269. Essa diferença
entre conjuntos impede prometer ausência de perdas em dados futuros.

O F1 externo por participante é 0,635538 (12), 0,853333 (30) e 0,522936 (47).
O agregado não significa melhora uniforme. Custo observado no round5: cerca de
0,0391 s/quadro de inferência; uma medição local, não um benchmark isolado.

## Organização, reprodução e conferência

- Candidato: `algoritmos/hibridos/blobs_escalas.py`, família Blobs independente.
  O módulo anterior `blobs.py` permanece intacto. `model.json` registra
  `inference_module=algoritmos.hibridos.blobs_escalas`; não carregar os modelos
  novos pela implementação antiga. O candidato não foi promovido ao módulo público.
- Executor: `scripts/hibridos/ciclo_blobs_escalas.py`; relatório automático:
  `scripts/analise/relatorio_blobs_escalas.py`; auditoria e índice:
  `scripts/analise/concluir_blobs_escalas.py`; seis testes comportamentais:
  `scripts/testes/test_blobs_escalas.py`.
- Modelo final:
  `algoritmos/hibridos/modelos/blobs/round5/batch__20261006T013526595618Z/`.
- Seis testes direcionados passaram. Predições serializadas de 6.654 avaliações
  de quadros dos candidatos foram reavaliadas, além de 1.068 dos controles.
  Equivalência após recarregar cada modelo em 45 quadros; disjunção dos folds;
  hashes dos originais/código; reprodução exata do round5.
- Seis PDFs publicados, 32 páginas renderizadas e revisadas visualmente.
  O round1 publica `relatorio_revisado.pdf`: somente rótulos sobrepostos das
  27 barras foram suprimidos; os valores permanecem na tabela. Original e código
  experimental congelado foram preservados. `revisao_layout.json` registra hashes.
- Registros: `verificacao_blobs_escalas_fechamento.json`,
  `verificacao_blobs_escalas_controles.json` e `revisao_relatorio.json` em cada batch.

```powershell
# Conferir saídas e reconstruir o índice, sem treinar nem executar detectores:
.venv/Scripts/python.exe -m scripts.analise.concluir_blobs_escalas
# Adicionar --renderizar para reconstruir as imagens de revisão dos PDFs.
```

O executor original gera cada PDF ao concluir o round e recusa sobrescritas.
Para regeneração integral, usar uma pasta de destino nova contendo o plano,
resumo e exemplos salvos, com o gerador de relatório. As versões exatas de código
e dependências constam do índice/modelos e dos arquivos de histórico. O fechamento
foi acrescentado depois dos experimentos e não alterou os fontes congelados.

## Próxima etapa proposta, não executada

Antes de novos vídeos ou de excluir o antigo, preparar um contraste controlado
para recuperar pequenos com propostas mais adequadas e negativos difíceis,
preservando o controle atual. A variante escura pode orientar esse desenho,
mas não deve ser simplesmente adicionada sem medir o aumento de FP. Delimitar
dados, orçamento, seleção e critérios com o pesquisador. Este ciclo está encerrado
no round5; não criar round6 nem reiniciar outra sequência por iniciativa própria.
