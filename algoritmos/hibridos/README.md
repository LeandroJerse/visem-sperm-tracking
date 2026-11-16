# Três algoritmos híbridos independentes

## Continuidade em26/10/2026

Os três módulos abaixo estão implementados. Além dos ciclos originais,
foram implementadas e executadas as variantes temporais e o ciclo de pequenos
até round5, mantendo clássico/híbrido separados. O código reutilizável dessas
variantes está em `algoritmos/temporal/`, `algoritmos/classicos/pequenos.py`,
`algoritmos/hibridos/pequenos.py` e `treino_pequenos.py`.
Implementação não implica superioridade: ganhos e perdas variam por família;
não foi demonstrada melhora geral dos pequenos. As escolhas são feitas antes
do painel final, nunca pela melhor tabela final.

Estado vigente: [estado da pesquisa](../../analise/estado_pesquisa.md).
Saídas atuais: [vídeos, imagens e PDFs](../../resultados/paineis_pequenos_20261020.html).
A documentação abaixo conserva referências dos ciclos originais.

| Arquivo | Pipeline completo |
|---|---|
| `limiarizacao.py` | Limiarização → atributos → SVM → detecções |
| `blobs.py` | Blobs → atributos → SVM → detecções |
| `watershed.py` | Watershed → atributos → SVM → detecções |

Cada módulo expõe `generate_candidates`, `train`, `load_model` e `predict`.
Cada um usa seu próprio modelo e rejeita configurações de outra família.
Nenhum precisa das predições dos outros dois. Não há fusão no fluxo ativo.

`comum.py`, `features.py`, `learning.py` e `proposals.py` são utilitários
compartilhados para evitar duplicação, não um quarto algoritmo. O caminho
ativo de inferência não importa executores de `scripts/`.

Os modelos reconstruídos ficam em `modelos/<familia>/roundN/<batch>/`.
Limiarização concluiu round5; blobs concluiu round5 e vídeos no ciclo anterior,
e um novo ciclo de imagens até round5. Watershed concluiu em18/10/2026 a
reavaliação do round0, rounds1–5, seleção e vídeos finais para classe0.
[Watershed: conclusão e limitações](../../analise/conclusao_watershed_hibrido_classe0.md).
[Watershed: todos os PDFs, imagens e vídeos](../../resultados/frame-to-frame/watershed_hibrido/classe0.html).
O controle multiclasse `watershed.py` venceu a seleção. Os candidatos de
`watershed_classe0.py` foram treinados e avaliados, mas não promovidos.
Modelos deste ciclo em `modelos/watershed/classe0/batch__20261018T132238524918Z/`;
carregar s000 com `watershed.load_model`, s001/s002 com
`watershed_classe0.load_model`. Cada modelo continua restrito à família watershed.
[Blobs: configuração, resultados e PDF do round1](../../analise/conclusao_round1_blobs_hibrido.md).
[Modelo e análise atuais da limiarização](../../analise/conclusao_rounds_limiarizacao_hibrida.md).
Após os rounds, a seleção e os vídeos foram concluídos:
[análise do fluxo](../../analise/conclusao_fluxo_limiarizacao_hibrida.md) e
[galeria dos 40 MP4s](../../resultados/videos/limiarizacao_hibrido/assistir.html).
Os cinco modelos dessa etapa ficam em `modelos/limiarizacao/selecao/`.
S017 foi escolhido antes da avaliação final; s004 liderou apenas o ranking
final descritivo. Não substituir automaticamente a escolha com esse ranking.
Consulte [o índice atual](../../analise/padronizacao_hibridos_round0.md) para
os caminhos exatos, PDFs e métricas. O lote `hibridos_v2` foi apagado pelo
pesquisador; suas referências antigas não são modelos carregáveis.

```python
from algoritmos.hibridos import blobs

# Substitua <batch> pelo batch registrado no índice.
model = blobs.load_model('algoritmos/hibridos/modelos/blobs/round0/<batch>')
boxes, classes, margins = blobs.predict(image, model)
```

`treinamento.py` contém seleção interna por participante e montagem dos
registros; `scripts/hibridos/executar_rodada.py` coordena I/O e execução.
Não há cópias do algoritmo nas novas pastas de resultados.

## Recuperação opcional de propostas

Correção atual de Blobs: `blobs_recuperacao.py` acrescenta uma passagem escura
à base de `blobs_escalas.py`, com geometria/cotas/cortes separados e NMS conjunto.
É componente da mesma família, não fusão de híbridos. Código conferido em testes
e propostas reais; SVM dessa correção ainda não treinado na base real.
[Estado, metodologia e limites](../../analise/conclusao_correcao_blobs_recuperacao.md).
O módulo anterior e seus modelos continuam intactos. Não inferir superioridade
de detecção a partir da cobertura de propostas.

O novo candidato Blobs está em `blobs_escalas.py`, dentro desta mesma família.
É um experimento independente do anterior, sem promover nem alterar `blobs.py`.
Expõe `propose`, `train`, `load_model` e `predict`. Os modelos novos registram
`inference_module=algoritmos.hibridos.blobs_escalas` em `model.json`; carregar
com esse módulo, nunca com a implementação antiga. Modelo do round5:
`modelos/blobs/round5/batch__20261006T013526595618Z/`.
[Conclusão, validação LOGO e limitações](../../analise/conclusao_blobs_escalas_logo.md).
[Comparação dos seis rounds e PDFs](../../resultados/frame-to-frame/blobs_hibrido/comparacao_escalas_logo.html).
O critério de substituição não foi cumprido; nenhum dado antigo foi excluído.
As opções abaixo pertencem ao fluxo anterior, não ao novo candidato escalas/LOGO.

`generate_candidates(image, config)` aceita `recovery`:

- `none` (padrão): reproduz as propostas dos modelos existentes.
- `polarity`: preserva essas propostas e acrescenta candidatos claros e
  escuros gerados exclusivamente pelo mesmo método.
- `local_geometry`: acrescenta também uma passagem com CLAHE, correção de
  fundo e margem de dois pixels. Remove apenas caixas exatamente iguais.

Limiarização usa limiar adaptativo na recuperação; blobs usa LoG com sigma
entre 2 e 10; watershed usa máscara adaptativa e distância mínima de três
pixels entre sementes. Os parâmetros ficam no próprio módulo de cada
algoritmo. `recuperacao.py` apenas aplica as passagens e reúne as caixas da
mesma família. As opções são condições compostas: o experimento não isola
o efeito causal de cada parâmetro.

Essas opções ainda não foram usadas para retreinar os SVMs. Não altere a
configuração de um modelo congelado para apresentá-lo como modelo validado
com recuperação. Mais propostas não significam maior precisão final.

## Filtragem opcional da recuperação

`recovery_filter` é um dicionário opcional com `iou` (NMS), `min_side`
(pixels), `max_aspect` (razão entre os lados) e `min_contrast` (desvio
padrão de intensidade na imagem original normalizada em 0–1). Valores
inválidos são rejeitados. A filtragem preserva todas as caixas do detector
original e atua somente nas propostas adicionais. Sem esse dicionário,
o comportamento anterior permanece igual.

O código está em `filtragem.py`, compartilhado como utilitário sem combinar
famílias. Não há limite arbitrário de quantidade de candidatos. Os perfis
testados e a seleção conservadora apenas no treino estão documentados em
`diagnostico_filtragem/` de cada família. A opção escolhida por esse critério
não se torna automaticamente o padrão de inferência ou um modelo treinado.
