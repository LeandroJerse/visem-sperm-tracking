# Transição dos experimentos para a redação — 23/11/2026

## Decisão de trabalho

Há base experimental suficiente para iniciar a revisão autoral da monografia no
escopo de detecção e rastreamento descrito no guia de redação. Isso não equivale
a aceite acadêmico nem a comprovação de generalização. A primeira versão já
existe: `monografia/monografia.pdf`, com 69 páginas. A próxima etapa é trabalhar
essa versão, sem aguardar um resultado experimental melhor.

O round1 está tecnicamente encerrado (`completed_audited`), com r1c01 mantido.
r1c03 terminou com 120 épocas, melhor época 70. Não há candidata promovida nem
motivo decorrente desse round para reaplicar o rastreamento. Nenhuma busca de
parâmetros, validação cruzada ou rodada adicional integra esta transição.

## Argumento central e evidências

| Questão | Resposta que a redação pode sustentar | Evidência local | Limite obrigatório |
|---|---|---|---|
| Como se comparam as famílias? | A ordenação depende da agregação; YOLO lidera F1 micro e Blobs híbrido lidera macro no painel final histórico. | `analise/sintese_global_20261028/analise_global.md` | São pipelines e orçamentos distintos, poucos participantes e dados previamente expostos. |
| Quanto pesa a geometria? | A calibração das caixas aumenta a concordância com as anotações, sem acrescentar indivíduos. | `analise/analise_geometria_20261116.md` | Ganho geométrico não resolve ausência de detecções nem cobertura dos pequenos. |
| O round1 resolveu as perdas? | Não: nenhuma candidata superou o controle na seleção; as três condições têm cobertura final nula de pequenos. | `analise/analise_yolo_round1_20261122.md` | Uma execução por condição; os contrastes não isolam todos os fatores alterados. |
| O que limita o rastreamento? | O contraste com o oráculo aponta forte restrição associada à detecção nas sequências avaliadas. | `analise/analise_rastreamento_20261116.md`; `analise/conferencia_trackeval_20261122.md` | Não atribuir todo erro exclusivamente à detecção; persistem falhas de associação. Não houve validação clínica. |

## Ordem concreta de revisão autoral

1. **Método:** conferir se a descrição corresponde ao que foi feito. Priorizar
   partições, exposição histórica, mudanças de métrica, congelamento e retomada
   do treino. Critério de saída: autor consegue explicar cada decisão sem
   depender do histórico do chat.
2. **Resultados:** ler cada tabela junto do parágrafo que a interpreta.
   Distinguir micro/macro, geometria/localização, seleção/final e contagem por
   quadro/indivíduo único. Critério de saída: cada afirmação aponta para uma
   tabela ou evidência e explicita a principal limitação.
3. **Conclusão:** responder às três perguntas da introdução com o alcance dos
   resultados existentes. Manter o resultado negativo do round1 e as perdas de
   pequenos. Critério de saída: nenhuma conclusão exige experimento inexistente.
4. **Introdução e relacionados:** alinhar motivação, objetivos e contribuição
   ao trabalho efetivamente realizado. Conferir o título com o orientador e
   resolver o tratamento bibliográfico de Urbano e SVIA.
5. **Resumo e abstract:** ajustar por último, depois das decisões autorais.
   Conferir equivalência entre idiomas, números e limites do estudo.
6. **Entrega:** após alterações, recompilar e inspecionar o PDF atualizado,
   verificar citações e referências cruzadas e obter o aceite acadêmico.

## Pendências e condição de resolução

| Pendência | Situação | Como encerrar |
|---|---|---|
| Urbano (2017) e SVIA | Textos integrais ainda não conferidos; alcance das fontes explicitado no capítulo. | Conferir textos integrais ou limitar a discussão às fontes realmente consultadas, com atribuição bibliográfica adequada; não apagar o marcador sem resolver a questão. |
| Declaração de uso de IA | Marcador explícito no método. | Autor e orientador definem formato e localização; descrever apenas usos efetivos, incluindo apoio à programação, análise e redação quando pertinentes. |
| Título e escopo acadêmico | Guia registra título sujeito à confirmação. | Confirmar aderência entre título, três perguntas e escopo executado. |
| Leitura autoral e orientação | Aceite não registrado. | Revisão integral pelo autor e devolutiva do orientador. A conferência técnica não substitui essa leitura. |

Essas pendências não impedem iniciar a revisão da escrita. Novos participantes,
validação cruzada, medidas de motilidade e recuperação dos pequenos permanecem
limitações ou trabalhos futuros; não são requisitos automáticos para fechar
este escopo do TCC.

## Conferência nesta retomada

- Lidos o estado vigente, manifesto de fechamento, conclusão, guia de redação
  e registro de verificação da monografia.
- SHA-256 do PDF corrente conferido contra o registro de 22/11:
  `268b0441c35e8728252d1416e0729e087c1f318d1572ca59b41c28a3d771fcc0`.
  O arquivo é o mesmo da inspeção anterior de 69 páginas; não se afirma nova
  inspeção visual integral nesta retomada.
- Busca nos fontes `.tex` encontrou dois marcadores de revisão: referências
  bibliográficas e declaração de IA. Ausência de outros marcadores não equivale
  a ausência de problemas editoriais.
- Resultados, parâmetros, fontes LaTeX e PDF preservados nesta consolidação.
  Nenhum novo treino, teste experimental ou commit foi executado.
