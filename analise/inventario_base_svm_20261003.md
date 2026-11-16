# Inventário da base anotada para SVM

Data: 03/10/2026. Contagem somente de leitura, sem detector, treinamento,
seleção de parâmetros ou alteração das bases. Não foi fixada nova partição.

## Resultado da conferência

| Medida | Total |
|---|---:|
| Vídeos VISEM-Tracking com anotações locais | 20 |
| Imagens JPEG | 29.370 |
| Arquivos de anotação de detecção | 29.196 |
| Arquivos de anotação vazios | 0 |
| Ocorrências anotadas válidas | 656.335 |
| Normais (classe 0) | 612.377 — 93,30% |
| Aglomerados (classe 1) | 21.846 — 3,33% |
| Pequenos (classe 2) | 22.112 — 3,37% |
| Vídeos com normais / aglomerados / pequenos | 20 / 9 / 13 |

Ocorrências são objetos anotados por quadro, não indivíduos únicos. A mesma
entidade pode aparecer em muitos frames. Não foram contados IDs persistentes.
Os 29.196 arquivos `labels_ftid` foram apenas enumerados, não usados no treino
nem validados nesta etapa. Os 85 AVI originais de VISEM não representam 85
vídeos adicionais com caixas anotadas; o conjunto supervisionado local
inventariado é o VISEM-Tracking de 20 vídeos.

Todos os TXT de `labels/` foram lidos e tiveram formato, classe e coordenadas
normalizadas conferidos. As contagens coincidem com todas as 29.196 linhas
de `metadata/sperm_counts_per_frame.csv`, sem divergências ou linhas inválidas.
Não há anotações sem JPEG correspondente. Há 174 JPEG sem anotação, todos
no vídeo 23, conferidos nos intervalos históricos 823–972 e 1084–1107,
inclusive. Esses quadros
não são negativos de treinamento. Imagens e vídeos não foram decodificados;
a conferência de existência não certifica integridade visual ou qualidade dos rótulos.

## Distribuição por vídeo

Uso histórico refere-se ao ciclo de detectores clássicos da versão atual,
não à pasta externa `Train` nem à divisão antiga dos manifestos preservados.

| Vídeo | Uso histórico | Quadros anotados | Normais | Aglomerados | Pequenos |
|---|---|---:|---:|---:|---:|
| 11 | Desenvolvimento | 1.470 | 53.854 | 2.714 | 0 |
| 12 | Desenvolvimento | 1.470 | 34.483 | 1.470 | 3.404 |
| 13 | Seleção | 1.470 | 61.176 | 0 | 1.470 |
| 14 | Final | 1.470 | 5.029 | 721 | 0 |
| 15 | Desenvolvimento | 1.470 | 23.659 | 778 | 778 |
| 19 | Desenvolvimento | 1.470 | 26.957 | 5.880 | 173 |
| 21 | Desenvolvimento | 1.470 | 29.556 | 0 | 2.954 |
| 22 | Desenvolvimento | 1.470 | 15.983 | 0 | 0 |
| 23 | Desenvolvimento | 1.296 | 2.862 | 0 | 365 |
| 24 | Final | 1.470 | 91.596 | 5.880 | 0 |
| 29 | Seleção | 1.470 | 4.348 | 451 | 0 |
| 30 | Desenvolvimento | 1.470 | 16.034 | 0 | 0 |
| 35 | Desenvolvimento | 1.440 | 43.430 | 0 | 2.322 |
| 36 | Desenvolvimento | 1.470 | 65.058 | 0 | 1.470 |
| 38 | Final | 1.470 | 16.832 | 0 | 0 |
| 47 | Desenvolvimento | 1.470 | 7.296 | 0 | 739 |
| 52 | Seleção | 1.440 | 13.436 | 1.012 | 3.506 |
| 54 | Seleção | 1.470 | 38.326 | 2.940 | 997 |
| 60 | Desenvolvimento | 1.470 | 19.403 | 0 | 998 |
| 82 | Final | 1.500 | 43.059 | 0 | 2.936 |

| Uso histórico | Vídeos | Quadros anotados | Normais | Aglomerados | Pequenos |
|---|---:|---:|---:|---:|---:|
| Desenvolvimento | 12 | 17.436 | 338.575 | 10.842 | 13.203 |
| Seleção | 4 | 5.850 | 117.286 | 4.403 | 5.973 |
| Final | 4 | 5.910 | 156.516 | 6.601 | 2.936 |

Somente 11, 12, 15 e 19 têm aglomerados no desenvolvimento. Pequenos aparecem
em nove dos 12 vídeos de desenvolvimento. Nas imagens de amostragem histórica
(178 quadros em passos de 100, com as duas exclusões conhecidas), há 3.464
normais, 109 aglomerados e 134 pequenos: **3.707 ocorrências**. Isso é cobertura
das anotações, não quantidade de pares utilizáveis pela SVM.

## Identidade dos grupos e exposição

A tabela `participant_related_data_Train.csv` contém 20 linhas com 20 IDs
distintos; todos os IDs dos vídeos anotados aparecem nela. O catálogo VISEM
tem 85 linhas ID/vídeo. A descrição local não estabelece uma relação separada
entre ID de vídeo e ID de doador nem prova que inexistam gravações da mesma
pessoa com IDs diferentes. Portanto, o vínculo é compatível, mas não confirma
independência entre doadores. Valores clínicos não foram exportados nem são
propostos como características da SVM.

**Atualização da conferência em 03/10/2026:** a documentação oficial do
[VISEM](https://datasets.simula.no/visem/) e do
[VISEM-Tracking](https://datasets.simula.no/visem-tracking/) descreve `videos.csv`
como o vínculo entre arquivos de vídeo e participantes. Cruzamos o prefixo
do nome de cada um dos 20 vídeos locais com a coluna `video` dessa tabela:
cada prefixo possui exatamente uma linha, cujo `ID` coincide com o prefixo.
Os 20 IDs resultantes são distintos e coincidem com o conjunto de IDs de
`participant_related_data_Train.csv`. Portanto, a documentação da fonte e a
tabela local sustentam usar esse ID como grupo de participante. A ressalva
anterior foi resolvida no nível dos identificadores publicados, sem tentar
identificar pessoas ou comparar valores clínicos. Isso não constitui auditoria
independente da identidade real dos doadores.
Os dados já foram usados em experimentos anteriores. Preservar seu histórico;
o agrupamento atual e um novo classificador não criam um teste inédito.

## Recomendação baseada no inventário — ainda não implementada

1. Manter os seis quadros do round0 para inspeção visual. Para preparar o
   piloto supervisionado, partir da amostra histórica de 178 quadros dos 12
   vídeos de desenvolvimento e conferir os pares de cada classe por grupo.
   A cobertura real pode ser insuficiente após segmentação/pareamento.
2. Fixar treino/validação por grupo e verificar especialmente a distribuição
   dos quatro vídeos com aglomerados. Não sortear objetos individualmente.
   O número de folds depende dos grupos e dos pares disponíveis, não do total
   de 656 mil ocorrências. Não selecionamos a divisão neste inventário.
3. Extrair e armazenar características uma vez por configuração de segmentação,
   com hashes de entradas/código/parâmetros. Reutilizar a tabela bruta ao ajustar
   C/gamma; ajustar StandardScaler somente no treino de cada fold. Esse cache
   foi implementado em `scripts/limiarizacao/hibrido.py` (`extract` e
   `train --cache`), com testes sintéticos; ainda não executado na base real.
4. Ampliar gradualmente a amostra para incluir mais quadros,
   reduzindo o intervalo entre quadros quando necessário e mantendo uma
   regra previamente registrada. Evitar que normais de poucos vídeos dominem
   o treino; limites/amostragem por classe e grupo exigem definição prévia.
5. Não usar todos os 29.196 quadros em cada tentativa inicial. Primeiro medir
   custo e cobertura do piloto; depois ampliar a amostra de treinamento com
   configuração fixa e avaliar o efeito na validação. Class weights não eliminam
   o custo de processamento nem a redundância temporal.
6. Preservar os conjuntos históricos de seleção/final como comparação posterior,
   com as limitações de exposição já registradas. Treinar com todos os dados
   pode ser uma etapa operacional posterior, mas não permite avaliar nesse
   mesmo conjunto como se fosse independente.

## Arquivos e reprodução

- [Script do inventário](inventariar_base_svm.py): usa apenas a biblioteca
  padrão; não importa detectores ou bibliotecas de aprendizado.
- [Inventário completo](inventario_base_svm_20261003.json): totais, vídeos,
  contagens por quadro, lacunas, auditoria e hashes. Não contém valores clínicos.
- [Plano do round0](plano_round0_limiarizacao_svm.md): continua sendo proposta;
  este inventário resolve a contagem das anotações, não as pendências de treino.

```powershell
python analise/inventariar_base_svm.py --out analise/inventario_base_svm_nova_conferencia.json
```

O comando recusa saída existente e fora de `analise/`. O inventário inclui
um digest agregado dos caminhos/conteúdos dos TXT, hash da tabela auxiliar e
do script. Nenhuma anotação, imagem ou vídeo original foi alterado. Nenhum
modelo foi treinado, nenhum detector executado e nenhuma partição foi congelada.
