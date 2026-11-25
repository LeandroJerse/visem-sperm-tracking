# Mapa de revisão da monografia para a etapa E5 (25/11/2026)

Leitura integral, sem alteração. Caminhos relativos a `monografia/`.

## Título
- Atual (`monografia.tex:6`, `:42`, EN `:43`): "Detecção e Rastreamento de Espermatozoides em
  Vídeos Microscópicos: Métodos Clássicos, Híbridos e Aprendizado Profundo".
  Comentário `:37-40` guarda o título da proposta ("Análise e Predição de Trajetórias...").
- Predição e fluxo óptico já aparecem só como trabalho futuro (`introducao.tex:21`, `conclusao.tex:21`,
  `trabalhos_relacionados.tex:50`); Farnebäck só alinha quadros (`metodo.tex:133`, `fundamentacao.tex:93`);
  "predição" de Kalman em `fundamentacao.tex:142,144`, `metodo.tex:259`.
- Proposta de novo título: "Detecção e Rastreamento Multiobjeto de Espermatozoides em Vídeos
  Microscópicos: Comparação entre Métodos Clássicos, Híbridos e Profundos" / "Detection and
  Multi-Object Tracking of Spermatozoa in Microscopy Videos: A Comparison of Classical, Hybrid and Deep Methods".

## Escopo desatualizado ("um detector profundo", "melhores detectores")
`introducao.tex:7,28,39,47,48,50`; `metodo.tex:6,69`; `trabalhos_relacionados.tex:120-124`.

## Números escritos à mão (substituir pela nova comparação)
Resumo/abstract (linha 1); `conclusao.tex:7,9,11`; `resultados.tex:13,17,27,35,45,55,57,61,66,72,76,80,89,91,97,102,106,115,119,136,140`;
`metodo.tex:24,180,199,217,303`. Tabelas em `tabelas/` geradas por `scripts/monografia/gerar_tabelas.py`
(painéis, temporal, geometria, round1, rastreamento, modernos/nove sistemas) e `gerar_tabelas_modernos.py`
(figura modernos). Figuras `figs/f1_sistemas.pdf`, `figs/round1_participantes.pdf`, `figs/modernos_participantes.pdf`.

## Afirmações que mudam com a comparação justa
- Esforço desigual: `metodo.tex:203,301`; `resultados.tex:27,146`; `conclusao.tex:5,19`.
- Quatro participantes por painel: `introducao.tex:55,57,63`; `metodo.tex:13,24-26,28-44,55,57,238,293`;
  `resultados.tex:5,17,89,106,146`; `conclusao.tex:17`; `trabalhos_relacionados.tex:136`.
- "Validação cruzada não executada": `metodo.tex:205`; `conclusao.tex:17`.
- Rastreamento só dos dois melhores: `metodo.tex:269,275`; `resultados.tex:128`.
- Custo "sem isolamento": `resultados.tex:119`. Ameaças §4.9 `metodo.tex:288-303`.

## Pendências preservadas
`\rev` Urbano/SVIA (`trabalhos_relacionados.tex:54`); `\rev` declaração de IA (`metodo.tex:305`);
título a confirmar com o orientador. `monografia.toc` defasado. Nenhuma menção a assistente.
