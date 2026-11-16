# Correções implementadas e conferidas - 05/10/2026

O código de recuperação, treino e seleção foi implementado. Vinte testes passam.
A conferência limitada na base real verificou propostas; **não treinou nem validou
o novo SVM na base real**. Nenhum modelo foi promovido ou resultado anterior apagado.

[Plano e pesquisa](plano_correcao_blobs_recuperacao.md).
[Relatório gráfico](relatorio_correcao_blobs.pdf).
[Plano executável atual](plano_executavel_blobs_recuperacao_revisao2.json).

## Evidência real: mais pequenos têm proposta adequada

Mesmos 133 quadros e nove participantes de treino, quatro condições previamente
fixadas, 532 avaliações. Sem consultar desempenho externo ou vídeos.

| Condição | Normais cobertos / 2.872 | Pequenos cobertos / 93 | Propostas | Participantes com propostas positivas pequenas |
|---|---:|---:|---:|---:|
| Base do round5 | 2.268 | 7 | 6.569 | 1 |
| Base + escuros, margem 2 | 2.305 | 27 | 26.776 | 6 |
| Base + escuros, margem 6 | 2.371 | 78 | 26.766 | 7 |
| Base + escuros, margem 10 | 2.410 | 29 | 26.777 | 3 |

Margem 6 oferece positivos pequenos nos participantes 15, 19, 21, 23, 35, 36 e
60. É uma melhora no suporte de treino. Mas propostas quadruplicaram: não há
evidência de melhora de F1 final. Cobertura significa que existe uma caixa com
IoU >= 0,50, sem pareamento exclusivo. Não chamar esse resultado de 78 detecções
corretas ou de recall de 83,9% do detector. Não escolher automaticamente margem
6 como modelo final; as quatro condições permanecem na grade.

## Mudanças no código

- `algoritmos/hibridos/blobs_recuperacao.py`: componente da família Blobs com
  base clara/recuperação escura, cotas e geometria por passagem, deduplicação
  exata, cortes SVM por passagem e NMS conjunto. Não modifica os algoritmos
  congelados nem funde famílias. Duplicatas conservam a origem/corte da base.
- `scripts/hibridos/treino_blobs_recuperacao.py`: preparação conservadora de
  rótulos e mineração restrita a negativos explicitamente revisados, identificados
  por revisor, pixels, anotações e caixas. Um booleano isolado não autoriza mineração.
  Apenas treino do fold; negativos ambíguos continuam excluídos. Sem revisão,
  zero negativos difíceis. `review_manifest` empacota uma decisão humana existente;
  não faz revisão automaticamente e não deve ser chamado para aprovar todos os FP.
- `scripts/hibridos/selecao_blobs_recuperacao.py`: fronteira de Pareto para
  manter alternativas de pesquisa; promoção interna exige F1 estritamente maior
  sem perda de recall total/pequenos em relação ao controle. Empates não resolvidos
  mantêm controle. LOGO aninhado separa escolha e avaliação. Falta de pequenos em
  todo um conjunto interno deixa seu recall indefinido, explicitamente omitido,
  nunca convertido para zero. Nenhum novo peso de classe/métrica foi introduzido.
- Reutilização dos mesmos ajustes dentro de uma única chamada: conjuntos de
  participantes e configurações idênticos reaproveitam o modelo. Não há cache
  persistente entre bases ou versões. Limite de 180 ajustes para quatro condições
  e nove grupos, antes 333 sem reutilização. Com mineração auditada, são até oito
  condições pareadas e limite superior de 540 ajustes (dependendo do número
  efetivo de reajustes com negativos).
- `scripts/hibridos/preparar_blobs_recuperacao.py`: grade finita, controle
  pareado, orçamento, hashes, manifesto e rejeição de sobrescrita de planos.
  Sem negativos revisados, não desperdiça ajustes em condições de mineração
  que repetiriam exatamente o modelo sem mineração.
- `scripts/testes/test_blobs_recuperacao.py`: 14 testes novos, além dos seis
  anteriores. `scripts/analise/relatorio_correcao_blobs.py`: PDF regenerável a
  partir das verificações, sem executar detecção/treino novamente.

## Uso e próximos experimentos

```python
from algoritmos.hibridos import blobs_recuperacao
from scripts.hibridos import treino_blobs_recuperacao as training
from scripts.hibridos.selecao_blobs_recuperacao import nested

# Preparação por imagem de treino; review=None enquanto não houver revisão.
record = training.prepare(image, annotations, sample, config, review=None)
# Executar somente com a grade/manifestações e a etapa experimental aprovadas:
# outcome = nested(records_by_id, conditions, 'control', max_fits=180)
```

Os nomes acima são variáveis do executor do próximo experimento, não caminhos
ou dados preenchidos automaticamente. `nested` avalia a regra de seleção nos
folds externos e retorna, separadamente, a decisão para todo o treino. Não retorna
um modelo implantado. O modelo final precisa ser ajustado/salvo com proveniência
na etapa experimental autorizada. Os modelos antigos continuam usando seus
próprios módulos; os novos deverão registrar `blobs_recuperacao` como módulo.

```powershell
.venv/Scripts/python.exe -m unittest scripts.testes.test_blobs_recuperacao scripts.testes.test_blobs_escalas
# Apenas verificar/reler o plano atual; não treina nem roda propostas:
.venv/Scripts/python.exe -m scripts.hibridos.preparar_blobs_recuperacao --saida-plano analise/plano_executavel_blobs_recuperacao_revisao2.json
```

A revisão 2 é a atual. Planos inicial/revisão 1 foram preservados como versões
de preparação: a conferência de propostas corresponde ao inicial; depois houve
reutilização de ajustes e reforço da checagem dos negativos. Nenhum plano de
treinamento dessas revisões foi executado na base real. Nenhuma alteração do
gerador ocorreu depois da conferência das 532 propostas.

Verificações em `verificacao_propostas_blobs_recuperacao.json` e
`verificacao_codigo_blobs_recuperacao.json`; este último contém versões
arquivadas e prova de preservação dos 207 fontes do ciclo anterior. Os testes
incluem treino e inferência sintéticos, gravação/reabertura do modelo, cotas,
caixas, controles, hashes de revisão, mineração e separação dos participantes.

Próxima etapa: revisar exemplos de negativos difíceis e congelar a próxima
rodada com a grade e o protocolo aninhado, incluindo PDF automático e numeração
acordada. A melhor cobertura justifica esse teste; não justifica apagar o antigo
ou ir diretamente aos vídeos finais. A pesquisa fundamenta as técnicas no plano,
mas a validação completa do novo detector permanece pendente.
