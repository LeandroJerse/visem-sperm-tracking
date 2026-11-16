# Preparação temporal de imagens

`agregacao.py` combina uma janela de frames na geometria do quadro-alvo.
Não lê anotações, não treina e não mistura detecções de famílias diferentes.
O controle `k=1` retorna os pixels originais, sem transformação.

Métodos: média, mediana, extremo conforme polaridade, média/mediana alinhadas
por fluxo óptico e NLM temporal. Janelas pares são permitidas, exceto no NLM.
Nas bordas, a janela é deslocada para manter frames únicos, sem repetição.

As entradas continuam separadas:

- Clássicos: `algoritmos/classicos/temporal.py` chama o detector nativo da família.
- Híbridos congelados: `algoritmos/hibridos/temporal.py` usa o modelo da família.
- Híbridos retreinados para indivíduos0/2: `algoritmos/hibridos/individuos_temporal.py`
  mantém geração de propostas e modelo próprios por família. Compartilha código,
  não pesos nem predições entre limiarização, blobs e watershed.

Os executores estão em `scripts/temporais/`. Modelos ficam em
`algoritmos/hibridos/modelos/<familia>/temporal/`; os resultados e mídias não
contêm código Python. `historico/` guarda snapshots identificados por conteúdo.

O estado de execução não deve ser inferido da existência destes módulos:
consulte `analise/estado_pesquisa.md` e `resultados/ciclo_temporal_20261018.json`.
