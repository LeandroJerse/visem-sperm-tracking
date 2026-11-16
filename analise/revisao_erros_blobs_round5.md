# Revisão humana dos erros do Blobs pronta

Preparada em 06/10/2026, conforme autorização de revisão extensa. Não houve
treinamento, inferência nova, alteração das anotações ou promoção de modelos.

Página: `resultados/frame-to-frame/blobs_hibrido/round5/batch__20261006T133355275814Z/revisao_erros/index.html`.
No mesmo diretório: `casos.json`, `resumo.json`, `plano.json`, `verificacao.json`
e as 386 imagens em `imagens/`. Plano anterior à geração:
`analise/plano_revisao_erros_blobs_round5.md`.

## Conteúdo

386 casos de 129 quadros, dos participantes 11, 15, 19, 21, 22, 23, 35, 36 e 60.
Somente participantes de treino, usando predições OOF: base r5c01, RBF HOG
r5c07 e RBF compacto r5c02. Cada recorte mostra original, anotações e três
versões. Links permitem abrir o quadro inteiro de cada versão.

| Estrato | Casos |
|---|---:|
| Detecções sem correspondência da base | 72 |
| Detecções sem correspondência adicionais do RBF HOG | 72 |
| Detecções sem correspondência adicionais do RBF compacto | 72 |
| Normais perdidos pela base | 64 |
| Pequenos perdidos pela base, após seleção prioritária dos recuperados | 29 |
| Pequenos perdidos pela base e recuperados por pelo menos um RBF | 41 |
| Acertos normais de referência | 36 |

As cotas não foram preenchidas quando faltaram exemplos ou a deduplicação
removeu candidatos. Caixas com IoU >= 0,5 no mesmo quadro não se repetem na
revisão. Isso não elimina correlação entre quadros do mesmo vídeo. Os estratos
priorizam diagnóstico, portanto não representam proporções globais de erros.

## Como usar

1. Abra index.html no navegador local, mantendo a pasta de imagens e os demais
   resultados no lugar. Informe o nome do revisor.
2. Para cada alvo laranja, escolha a natureza do objeto e o problema principal
   da caixa. Use incerto quando não houver evidência suficiente. Observações
   podem distinguir o comportamento de cada versão.
3. Revise por participante ou tipo de caso; o filtro de pendentes facilita
   continuar depois. O navegador tenta salvar um rascunho local.
4. Exporte `revisao_erros_blobs_round5.json` ao interromper e ao concluir. Para
   retomar em outro navegador, importe esse JSON. Revisões parciais são válidas.
5. Entregue o JSON para analisar as causas antes de preparar outro treinamento.

Objeto: indivíduo (0 ou 2), artefato/fundo, aglomerado, incerto. Problema:
caixa adequada, caixa deslocada/tamanho inadequado, duplicação, indivíduo sem
detecção, possível falha/ausência de anotação, incerto. Estas duas dimensões
são independentes; nenhuma resposta é aplicada automaticamente à base ou SVM.
O termo FP descreve a avaliação contra as anotações, não um rótulo biológico.

## Conferências e limites

- Três testes Python passaram: seleção determinística/cotas/deduplicação,
  rejeição de dados fora do treino/anotações diferentes e validação de respostas.
- Teste JavaScript com DOM em memória passou: inicialização, filtros, navegação,
  persistência, exportação, importação válida/inválida e armazenamento indisponível.
- PNGs reabertos e comparados pixel a pixel na geração; hashes de todos os
  PNGs, entradas e código conferidos ao concluir. Todos os links locais existem.
- Inspeção visual de e0001, e0040 e e0200: painéis legíveis com o mesmo contexto.
- A inspeção interativa no navegador integrado não ocorreu: a política bloqueou
  URLs file://. Não foi contornada. Não alegar teste de integração em navegador;
  a interface pode ser aberta manualmente pelo pesquisador.
- As causas humanas ainda não foram medidas. As respostas estão pendentes.

Código: `scripts/analise/preparar_revisao_erros_blobs.py` e
`scripts/analise/templates/revisao_erros_blobs.html`; testes em
`scripts/testes/test_revisao_erros_blobs.py` e
`scripts/testes/test_revisao_erros_blobs_ui.cjs`. Versões de geração arquivadas
em scripts/historico/blobs/revisao_erros/, com hashes no plano.

Validação de respostas recebidas, sem aplicar rótulos nem treinar:

```powershell
.venv/Scripts/python.exe -m scripts.analise.preparar_revisao_erros_blobs resultados/frame-to-frame/blobs_hibrido/round5/batch__20261006T133355275814Z --validar-respostas CAMINHO_DO_JSON
```
