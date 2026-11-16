# Watershed: análise dos vídeos completos de seleção

Revisão: 03/10/2026. Batch: `batch__20260922T025735666411Z`.

Continuidade posterior: o pesquisador autorizou preparar a avaliação final.
O [plano final](plano_videos_final_watershed.md) está pronto, mantendo as cinco
configurações. O texto abaixo preserva as conclusões da análise; nenhum
experimento final foi executado durante a preparação.

## Resultado e recomendação

As cinco configurações congeladas concluíram **29.250 avaliações**, nos vídeos
13, 29, 52 e 54. **s063 permanece líder pelo F1 de indivíduos: 0,338306**.
A diferença para s064 é 0,001812, aproximadamente 0,181 ponto percentual.
Não há empate exato, mas essa diferença não demonstra superioridade estatística.

A liderança depende da composição dos vídeos. Recomenda-se manter **s063,
s064, s061, s062 e s098**, com os mesmos parâmetros, para a avaliação final
nos vídeos **14, 24, 38 e 82**, após autorização para preparar essa etapa.
Não foi identificado impedimento nas verificações realizadas. A avaliação
final não foi preparada nem executada nesta análise.

O [PDF de sete páginas](relatorios/watershed_videos_selecao_20261003/analise_videos_selecao_watershed.pdf)
preserva as quatro páginas do relatório original, com paginação atualizada,
e acrescenta sensibilidade, diagnóstico e conferência no mesmo padrão visual.
As [estatísticas completas](estatisticas_videos_selecao_watershed.json) e o
[script da auditoria](auditar_videos_selecao_watershed.py) registram a procedência.

## Integridade e limites da conferência

- **117 hashes de saídas**, correspondentes a 1.157.419.051 bytes, e
  **5.894 hashes de entradas/origens**, correspondentes a 57.410.021 bytes,
  conferidos sem divergência.
- Código arquivado: 51 arquivos conferidos pelo validador existente.
  PDF original e suas 67 fontes conferidos; cópias do manifesto e plano
  coincidem com os arquivos da execução.
- Validador existente: 29.250 linhas por quadro, cinco totais, vinte
  agregados por vídeo, configurações, alinhamento registrado e ranking.
- Auditoria adicional: todas as tabelas de anotações, detecções, pares e
  pendentes reconciliadas quadro a quadro. Conferidos caixas, índices,
  exclusividade dos pares, classes, IoU, TP/FP/FN, cobertura e matriz 0/2.
- Cardinalidade máxima do pareamento conferida de forma independente para
  ambos os grupos em todos os quadros. **O desempate pela soma das IoUs não
  foi recalculado**; os pares salvos foram preservados.
- Os vinte MP4s foram conferidos por hash e pelos registros de decodificação
  completa da execução. Não houve nova decodificação dos vídeos nem inspeção
  visual de todos os seus quadros nesta revisão. O PDF foi renderizado para QA.

As contagens representam ocorrências por quadro, não indivíduos únicos.
A conferência comprova consistência nos aspectos verificados, não correção
biológica das anotações ou ausência de qualquer erro possível.

## Resultado agregado

| ID | F1 imagens | F1 vídeos | Precisão | Recall | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| s063 | 0,342956 | **0,338306** | 0,372048 | 0,310176 | 38.232 | 64.529 | 85.027 |
| s064 | 0,341078 | 0,336495 | **0,377277** | 0,303670 | 37.430 | 61.781 | 85.829 |
| s061 | 0,315674 | 0,317409 | 0,294432 | **0,344275** | 42.435 | 101.690 | 80.824 |
| s062 | 0,302003 | 0,301701 | 0,292709 | 0,311263 | 38.366 | 92.706 | 84.893 |
| s098 | 0,291024 | 0,291061 | 0,341661 | 0,253515 | 31.248 | 60.211 | 92.011 |

A ordem das cinco permaneceu igual à seleção em imagens. s063 tem 802 TP a
mais que s064, ao custo de 2.748 FP adicionais. s061 oferece maior recall,
mas seu aumento de falsas detecções reduz o F1. O F1 principal é calculado
das contagens somadas; não é média dos F1 dos quadros ou dos vídeos.

## Variação entre vídeos e sensibilidade

| ID | Vídeo 13 | Vídeo 29 | Vídeo 52 | Vídeo 54 |
|---|---:|---:|---:|---:|
| s063 | 0,225261 | 0,230534 | 0,550937 | **0,357089** |
| s064 | 0,225261 | 0,259717 | 0,552732 | 0,347535 |
| s061 | **0,367565** | 0,015677 | 0,388212 | 0,289176 |
| s062 | 0,366200 | 0,016698 | 0,384701 | 0,245069 |
| s098 | 0,167896 | **0,426521** | **0,553333** | 0,262002 |

Nenhuma configuração é a melhor em todos os vídeos. O vídeo 29 evidencia
a fragilidade de s061/s062, enquanto s098 apresenta o melhor resultado nele.

Mantendo a análise descritiva já utilizada na seleção em imagens, retirou-se
um vídeo por vez e recalculou-se o mesmo F1 das contagens remanescentes:

| Vídeo retirado | Líder | F1 da líder | Ordem das cinco |
|---|---|---:|---|
| 13 | s063 | 0,402652 | s063, s064, s098, s061, s062 |
| 29 | s063 | 0,344565 | s063, s064, s061, s062, s098 |
| 52 | s061 | 0,301563 | s061, s063, s064, s062, s098 |
| 54 | s062 | 0,337052 | s062, s061, s064, s063, s098 |

A liderança muda em duas das quatro retiradas. Isso revela sensibilidade,
sem substituir o ranking oficial. Não é validação cruzada: não houve treino,
ajuste de parâmetros ou avaliação em novos dados. Não foram criados testes
de significância, intervalos de confiança ou critérios de seleção adicionais.

Também há quadros com indivíduos anotados e nenhum acerto de localização:

| ID | Vídeo 13 / 1.470 | Vídeo 29 / 1.470 | Vídeo 52 / 1.440 | Vídeo 54 / 1.470 |
|---|---:|---:|---:|---:|
| s063 | 668 | 635 | 0 | 0 |
| s064 | 668 | 635 | 0 | 0 |
| s061 | 267 | 1.345 | 2 | 3 |
| s062 | 267 | 1.348 | 2 | 5 |
| s098 | 671 | 87 | 0 | 0 |

Essa tabela descreve falhas ao longo dos quadros; não mede persistência de
identidades nem a duração de sequências consecutivas sem acerto.

## Cobertura e classificação

Referência: 117.286 normais, 5.973 pequenos e 4.403 aglomerados.

| ID | Normais localizados | Pequenos localizados | Aglomerados localizados | F1 aglomerados | Pequenos com classe correta |
|---|---:|---:|---:|---:|---:|
| s063 | 38.099 | 133 | 2.345 | 0,457249 | 0 |
| s064 | 37.301 | 129 | 2.674 | 0,489699 | 0 |
| s061 | 41.617 | 818 | 3.089 | 0,240174 | 1 |
| s062 | 37.691 | 675 | 2.730 | 0,209300 | 1 |
| s098 | 31.142 | 106 | 2.796 | **0,557139** | 0 |

s063 localizou apenas **2,23% dos pequenos**, e todos receberam classe normal.
s061 chegou a 13,69% de cobertura de pequenos, mas classificou corretamente
apenas uma ocorrência. A acurácia condicional alta reflete o predomínio de
normais entre os pares e exclui as perdas; não demonstra boa classificação.

Todas as configurações aceitam regiões a partir de 120 pixels e classificam
como pequeno somente áreas até 120. Portanto, a classe pequeno fica restrita
a regiões com exatamente 120 pixels. Essa limitação permanece registrada;
não foi corrigida utilizando os dados de seleção.

## Diagnóstico das 85.027 perdas de indivíduos de s063

Foram comparadas as caixas dos indivíduos perdidos com **todas as caixas
emitidas** no mesmo quadro. As categorias são exclusivas e aplicadas na ordem:

| Diagnóstico | FN |
|---|---:|
| Caixa individual com IoU suficiente, indisponível no pareamento exclusivo | 533 |
| Sem o caso anterior; caixa emitida como aglomerado com IoU suficiente | 201 |
| Sem os casos anteriores; sobreposição com caixa emitida, mas IoU insuficiente | 39.070 |
| Nenhuma sobreposição com caixa emitida | 45.223 |
| **Total** | **85.027** |

Nas 39.070 sobreposições insuficientes, a IoU mediana foi **0,3833**;
quartis 0,2950 e 0,4469. A razão mediana entre a área da melhor caixa emitida
e a área anotada foi **0,5118**, com quartis 0,4038 e 1,7799. A caixa emitida
era menor em **26.047 casos**. Há também regiões maiores que a referência.

Este diagnóstico difere do realizado em imagens: **não há geometria de todas
as regiões rejeitadas salva nos vídeos**. Ausência de sobreposição com uma
caixa emitida não prova ausência de candidato. Não é possível atribuir todas
essas perdas ao filtro de área, nem estimar ganho com redução do filtro ou
expansão das caixas sem um novo experimento. Nenhuma dessas mudanças foi feita.

## Tempo do detector

| ID | Média ms/quadro | Mediana ms/quadro | P95 ms/quadro |
|---|---:|---:|---:|
| s063 | 41,646 | 40,283 | 55,884 |
| s064 | 41,994 | 39,315 | 54,763 |
| s061 | 57,333 | 49,854 | 91,558 |
| s062 | 58,653 | 51,800 | 89,514 |
| s098 | 44,823 | 42,615 | 57,036 |

Estatísticas descritivas dos tempos salvos. Excluem decodificação, avaliação,
desenho e gravação. Ambiente e ordem da execução limitam comparações finas;
não representam a velocidade integral da aplicação ou um benchmark controlado.

## Limites e continuidade

Os mesmos vídeos já forneceram as imagens de seleção. Quadros consecutivos
são dependentes, e quatro vídeos não permitem garantir generalização ou
superioridade estatística. O histórico de exposição aos dados deve permanecer
na discussão metodológica, inclusive para a partição chamada de avaliação final.

A análise fundamenta a continuidade das cinco configurações congeladas. Não
fundamenta nova busca de hiperparâmetros nesses dados nem escolha automática de
uma vencedora final. O próximo passo proposto é preparar a avaliação final,
mediante autorização específica, preservando os parâmetros e critérios vigentes.

## Arquivos produzidos e reprodução

- `analise/analise_videos_selecao_watershed.md`: esta análise.
- `analise/estatisticas_videos_selecao_watershed.json`: evidências e estatísticas.
- `analise/auditar_videos_selecao_watershed.py`: auditoria sem executar detectores.
- `analise/gerar_analise_videos_selecao_watershed.py`: composição do PDF.
- `analise/relatorios/watershed_videos_selecao_20261003/`: PDF e registro de hashes.

A auditoria usa NumPy e as dependências importadas pelo validador do projeto;
o PDF usa ReportLab e pypdf. Nesta revisão, as dependências ausentes foram
instaladas isoladamente em `tmp/watershed_analysis_deps/`, sem modificar os
requisitos dos experimentos. O runtime foi Python 3.12.14; nenhuma detecção
foi reexecutada nesse ambiente. Para reproduzir com as dependências disponíveis:

```powershell
python -B -X utf8 analise/auditar_videos_selecao_watershed.py
python -B -X utf8 analise/gerar_analise_videos_selecao_watershed.py
```

As saídas desta revisão são separadas do batch; os resultados experimentais,
dados originais, configurações e relatório histórico foram preservados.
