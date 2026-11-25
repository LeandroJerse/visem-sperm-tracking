# Revisão da monografia — estado final de 22/11/2026

A versão corrente contém 69 páginas e incorpora o round1 encerrado. Foram
revisados introdução, fundamentos, trabalhos relacionados, método, resultados,
conclusão, resumo e abstract; tabelas/figuras são geradas dos JSONs.
A inspeção de layout cobriu as 69 páginas, com ampliação das páginas 56–59.
Não há `??` nem chaves bibliográficas citadas ausentes. O modelo bcc.cls não
foi alterado. A lista de siglas e o fim da introdução tiveram paginação ajustada.

A revisão independente confirmou números e interpretação; uma concordância
na legenda gerada foi corrigida. O PDF foi recompilado após a correção.
Avisos do template: vbox da capa sem corte visível e BibTeX dos capítulos
sem bibliografia própria; bibliografia global presente e conferida.

Pendências para a versão de entrega: conferir texto integral de Urbano (2017)
e SVIA (escopo das fontes atual explicitado); decidir com o orientador a
declaração de IA; leitura integral e aceite acadêmico. CV não executada,
sem novo rastreamento e sem ampliação dos parâmetros.

Evidência: `verificacao_monografia_20261122.json`. Backup local final:
`tmp/backup_monografia_20261122_round1_fechado.zip` (não é backup externo).

## Histórico da revisão inicial e das etapas intermediárias

# Revisão da monografia — 22/11/2026

Escopo autorizado: revisão dos capítulos existentes durante o fechamento do
round1, sem novas buscas de parâmetros. Cópia anterior em
`tmp/backup_monografia_20261122_antes_revisao.zip` (mesmo disco; não é backup externo).

## Alterações

- Introdução: objetivos contemplam os contrastes já planejados; qualificação
  dos participantes excluídos do ajuste por ciclo; hipótese de geometria
  explicitamente posterior à inspeção de resultados.
- Fundamentação: referência primária da documentação do scikit-learn para
  agrupamento por participante e risco de vazamento.
- Método: fontes para COCO/pré-treino, AdamW, PyTorch, SciPy e TrackEval;
  retirada de classificação metodológica genérica sem fonte; distinção entre
  escolha congelada e teste independente; registro da interrupção do round1.
- Relacionados: retirada da antecipação numérica dos resultados próprios;
  lacunas limitadas ao conjunto de trabalhos analisados, sem reivindicação
  de inexistência de abordagens em toda a literatura.
- Rótulos dos capítulos de resultados/conclusão acrescentados. Destinos
  automáticos únicos de hyperref; modelo `bcc.cls` preservado.

## Fontes conferidas nesta revisão

- AdamW: https://arxiv.org/abs/1711.05101 e PDF da ICLR 2019
  https://openreview.net/pdf?id=Bkg6RiCqY7.
- PyTorch: https://arxiv.org/abs/1912.01703.
- SciPy: https://scipy.org/citing-scipy/ e DOI 10.1038/s41592-019-0686-2.
- Agrupamento: https://scikit-learn.org/stable/modules/cross_validation.html.
- Pré-treino: https://docs.ultralytics.com/models/yolo11/ (seção COCO).
- TrackEval: https://github.com/JonathonLuiten/TrackEval (citação dos autores).

Não se afirma nova verificação integral das referências preexistentes.

## Pendências materiais

- Resultados, conclusão, resumo e abstract ainda não redigidos.
- Round1 e reaplicação do rastreamento, se houver promoção: não antecipar.
- Validação cruzada: sem plano/materialização nesta etapa; não descrever como executada.
- Artigos Urbano/DeepSperm/SVIA: conferir textos completos conforme marcador existente.
- TrackEval: referência incluída não significa validação executada.
- Título e declaração de uso de IA: decisões do pesquisador/orientador.
- Renderização inicial: 56 páginas; capa com aviso de caixa vertical excedida,
  sem corte aparente no contato; lista de siglas ocupa duas páginas.
- BibTeX por capítulo não tem bibdata/bibstyle porque a bibliografia é global;
  verificar a compilação principal e referências efetivamente resolvidas.

## Conferência adicional

- DeepSperm: texto completo acessível no repositório institucional de um
  coautor; arquitetura e resultados citados conferem com o artigo:
  https://informatika.stei.itb.ac.id/~rinaldi.munir/Penelitian/Makalah_Jurnal_Priyanto_Elsevier.pdf.
- Urbano: cópia encontrada retorna 404; SVIA: editora retorna 403. As
  limitações de leitura permanecem explícitas, sem alegar revisão integral.
- Compilação após correções: exit 0, 56 páginas, zero chaves bibliográficas
  ausentes e zero ocorrências de `??` no texto extraído. Seis marcadores
  editoriais restantes. Destinos PDF duplicados corrigidos.
- Contatos das 56 páginas inspecionados; páginas de método e referências
  conferidas em renderização maior. Os capítulos finais continuam rascunhos.

## Avanço na continuidade

- Capítulo de resultados redigido com fontes existentes; round1 ainda
  aguardando resultados completos. PDF intermediário: 64 páginas.
- Conferência TrackEval concluída: HOTA/IDF1 equivalentes numericamente
  nas 48 combinações congeladas; um par de diferença em CLEAR na seleção
  por epsilon. Resultados finais coincidentes. Marcador substituído por
  descrição verificável e ressalva sobre escopo da conferência.
- Conferência: `conferencia_trackeval_20261122.md` e respectivos JSONs.

## Redação dos capítulos finais durante o treinamento

- Conclusão, resumo e abstract redigidos com resultados já conferidos; a
  incorporação do round1 permanece marcada até seu fechamento efetivo.
- Validação cruzada descrita como prevista e não executada, sem marcador
  sugerindo resultados existentes. Não foram iniciados novos treinamentos.
- PDF intermediário recompilado: 66 páginas, sem `??`; resumos e conclusão
  inspecionados em `tmp/pdfs/monografia_resumos_20261122/contact.png`.
- Revisão independente dos resultados e método: números e interpretação
  coerentes com as evidências. Verificador TrackEval passou a exigir o commit
  fixado e árvore limpa antes dos imports; três testes passaram, e o checkout
  real foi novamente conferido. Nenhuma fórmula ou trajetória foi modificada.
- Ajustes conceituais: FP e FN de um pareamento perdido não representam
  necessariamente indivíduos distintos; não há garantia de queda de F1 maior
  que a de precisão/recall. A calibração preserva centros antes do recorte;
  o recorte nas bordas pode deslocá-los. Texto reconciliado com o código.
- Congelamento descrito dentro de cada ciclo, distinguindo a influência da
  exposição histórica sobre hipóteses posteriores.

- Treinamentos incorporados ao método/resultados: r1c02 115 épocas/best65;
  r1c03 120/best70. Explicado que close_mosaic não chegou a ser acionado.
- Preparadas tabelas geradas de sensibilidades e de classificação condicional
  acompanhada da cobertura da classe 2. Siglas ajustadas ao guia de redação.
