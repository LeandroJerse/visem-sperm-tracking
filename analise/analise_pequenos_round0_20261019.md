# Pequenos — análise do round0

Seis linhas concluídas. Esta rodada reproduz controles, não testa ainda uma
melhoria nova. São 133 quadros de nove participantes de desenvolvimento,
2872 ocorrências classe0 e 93 classe2. Pesos completos previamente ajustados
nesses participantes: **não OOF, não avaliação independente**. Nenhum novo fit.

| Família | Variante/entrada | F1 indivíduos 0+2 | Pequenos localizados |
|---|---|---:|---:|
| Limiarização | clássico k1 | 0,059867 | 3/93 |
| Limiarização | híbrido k1 | 0,461261 | 0/93 |
| Limiarização | híbrido mediana alinhada k7 | 0,468925 | 0/93 |
| Blobs | clássico k1 | 0,449558 | 3/93 |
| Blobs | clássico mediana alinhada k9 | 0,462502 | 3/93 |
| Blobs | híbrido k1 | 0,720462 | 0/93 |
| Blobs | híbrido máximo k3 | 0,705031 | 0/93 |
| Watershed | clássico k1 | 0,410825 | 9/93 |
| Watershed | híbrido k1 | 0,513715 | 5/93 |

F1 usa pareamento exclusivo IoU≥0,50, somando TP/FP/FN. Não comparar diretamente
estes valores com os vídeos finais anteriores: conjuntos e unidades diferem.
Nenhuma referência congelada foi substituída em função deste diagnóstico.

## Onde os pequenos são perdidos

- Limiarização híbrida: propostas cobrem 33/93 pequenos em ambas as entradas;
  após o corte SVM, nenhum mantém caixa válida. Há deficiência tanto de geração
  (60 sem cobertura) quanto de aceitação dos que possuíam proposta válida.
- Blobs híbrido k1: propostas cobrem 7/93; corte conserva cobertura de1;
  saída após supressão não cobre nenhum. No máximo k3: cobertura6→0 no corte.
  O alto F1 agregado deste controle não significa boa detecção de pequenos.
- Watershed híbrido: cobertura9→5 após corte e permanece5 até a saída.
  A geração já deixa84 sem cobertura, antes de qualquer melhoria no filtro.
- Nos clássicos, apenas saída nativa e saída dos indivíduos estão instrumentadas.
  Não atribuir suas perdas a estágios internos que não foram medidos.

Cobertura de propostas é não exclusiva: não equivale a recall e não deve ser
somada entre estágios como causas independentes. Cada previsão salva inclui
IDs das anotações cobertas por estágio e pares/pendentes finais para auditoria.
Para Blobs binário, métricas de subtipo são não aplicáveis; localização segue válida.

## Continuidade aprovada

Implementar os seis perfis espaciais de cada família no round1, sem fusão:
limiarização global/local/top-hat; LoG/DoG em escalas pequenas no Blobs;
máscaras e marcadores próximos no Watershed. Comparar cobertura e custo antes
da shortlist de geometria; o reajuste SVM permanece previsto no round3.
Não tentar resolver propostas inexistentes apenas baixando o corte do filtro.

21 testes passaram; nove condições reproduziram exatamente caixas/classes/escores
no quadro15:0. As 1197 inferências completas foram verificadas estruturalmente;
igualdade com execução histórica foi testada nessa amostra delimitada, não em
todos os quadros. Seis PDFs, 30 páginas conferidas e 1197 imagens legíveis.

[PDFs e galerias](../resultados/ciclo_pequenos_20261019.html) ·
[Auditoria](auditoria_pequenos_round0_20261019.json) ·
[Plano](plano_pequenos_20261019.md).

Após concluir este ciclo, planejar YOLO com uma classe indivíduo reunindo0/2,
sem alvo tipo1. Preservar originais, explicitar tratamento das regiões tipo1 e
separação por participante. O pesquisador executará o comando de treinamento;
nenhum treino YOLO foi iniciado.
