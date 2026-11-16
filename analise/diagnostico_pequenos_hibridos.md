# Diagnóstico dos pequenos e correção de arquitetura

04/10/2026. Análise dos modelos individuais congelados; sem novos treinamentos.

## Arquitetura determinada pelo pesquisador

Existem três algoritmos independentes em `algoritmos/hibridos/`:
`limiarizacao.py`, `blobs.py` e `watershed.py`. Cada módulo expõe geração de
candidatos, treinamento, carregamento do próprio modelo e inferência completa.
Utilitários compartilhados não combinam resultados de métodos diferentes.

A fusão anterior foi retirada do executor ativo e preservada em
`analise/historico_hibridos/fusao_v2.py` exclusivamente como histórico.
O nome `hibridos_v2` identifica o lote de resultados já gravado, não uma nova
arquitetura ou um quarto algoritmo. Não houve movimentação ou sobrescrita
de modelos ou PDFs. Os scripts antigos de rodadas combinadas exigem indicação
explícita de reprodução histórica.

Conferência: 18 testes passaram; as 135 inferências (45 por algoritmo)
reproduziram caixas, classes e margens dos modelos congelados. O carregamento
dos módulos ativos não importa `scripts`. Registro em
`verificacao_arquitetura_hibridos.json`.

## Em qual etapa os pequenos são perdidos

Foram examinadas todas as 41 ocorrências anotadas como classe 2 no painel:
33 no vídeo 12 e oito no vídeo 47. Não são 41 indivíduos únicos. A dimensão
mediana da caixa anotada é 18 × 17 pixels. Mantido IoU mínimo de 0,50.

| Algoritmo independente | Sem proposta com IoU suficiente | Rejeitados pelo SVM | Localizados |
|---|---:|---:|---:|
| Limiarização | 35 | 4 | 2 |
| Blobs | 41 | 0 | 0 |
| Watershed | 41 | 0 | 0 |

As categorias indicam a primeira etapa que impede a localização, conferida
contra as predições salvas. Não se trata apenas de confundir a classe 0 com
a 2: ambas já contam como indivíduo no protocolo. O gargalo principal está
antes do classificador, na geração/geometria das propostas.

O treino de blobs recebeu somente três candidatos rotulados como pequenos,
todos do participante 35; watershed recebeu dez, sendo nove de 35 e um de
21. Limiarização recebeu 68, distribuídos por três participantes. São
candidatos de treino, não necessariamente objetos únicos. Mais quadros
anotados não garantem que pequenos cheguem ao treinamento: o gerador pode
eliminá-los antes.

As imagens de diagnóstico exibem os 41 casos, com anotações em verde e a
melhor proposta de limiarização em azul quando visível. Na primeira página,
várias cabeças anotadas são escuras e não têm interseção com propostas;
isso sustenta investigar a polaridade, sem demonstrar que apenas invertê-la
resolverá o problema. Os modelos atuais privilegiam estruturas claras.

## Próximo ajuste a propor separadamente para cada algoritmo

- Limiarização: cobertura de cabeças escuras/baixo contraste e geometria das
  caixas, antes de alterar novamente os hiperparâmetros do SVM.
- Blobs: escala, polaridade, filtro de área e margem de caixa; medir primeiro
  a cobertura dos pequenos e seu suporte por participante no treino.
- Watershed: máscara inicial e filtros das regiões, depois sementes e
  separação. O SVM não recupera uma cabeça que não virou proposta.

Esses ajustes ainda não foram executados. Não houve nova rodada.

Evidências: `resultados/frame-to-frame/hibridos_v2/diagnostico_pequenos/`
contém `summary.json`, `cases.json`, `provenance.json` e quatro painéis de
imagens. O diagnóstico preserva também a leitura da fusão histórica, mas
ela não orienta a arquitetura ativa determinada pelo pesquisador.
