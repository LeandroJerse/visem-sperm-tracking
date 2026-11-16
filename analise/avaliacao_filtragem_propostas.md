# Filtragem das propostas adicionais

04/10/2026. Etapa concluída sem retreinamento dos SVMs e sem novos rounds.

Sete condições predefinidas foram comparadas em 133 quadros de treino por método. A elegibilidade exigiu preservar cada ocorrência individual já coberta com IoU >= 0,50. Escolhida a menor quantidade média de candidatos entre as condições elegíveis. Depois, somente raw e a condição escolhida foram conferidas nos 45 quadros exploratórios, sem reajuste.

## Resultado no painel exploratório

| Método | Perfil elegível escolhido | Candidatos/quadro antes → depois | Redução | Indivíduos perdidos | Pequenos preservados |
|---|---|---:|---:|---:|---:|
| limiarizacao | dedup95 | 2590.578 → 2590.200 | 0.015% | 0 | 16/41 |
| blobs | dedup95 | 3175.711 → 3175.667 | 0.001% | 0 | 2/41 |
| watershed | dedup95 | 3992.644 → 3992.644 | 0.000% | 0 | 11/41 |

## Conclusão

A remoção quase exata (NMS 0,95) preservou a cobertura, mas não resolveu o excesso de propostas. Acrescentou aproximadamente 0,050/0,084/0,106 segundo por quadro para limiarização/blobs/watershed, sem redução relevante de candidatos. Não foi ativada como padrão.

As combinações mais fortes reduziram candidatos, mas perderam indivíduos no treino. A NMS 0,85 já perde indivíduos; os perfis de contraste também contêm essa NMS e filtros geométricos. Logo, estas comparações não permitem atribuir todas as perdas ao contraste nem concluir que qualquer filtragem é inviável.

Próximo passo proposto, não executado: isolar contraste, geometria e supressão no treino, usando as caixas em cache. Manter separado o efeito de cada filtro antes de decidir sobre retreinamento. Não aumentar a agressividade de todos os filtros simultaneamente.

A cobertura não é recall final, não exige pareamento exclusivo e não mede classificação, precisão ou F1. Os quadros são correlacionados; o painel já foi observado historicamente. Tempos são aproximados, com execução concorrente parcial entre processos; não são benchmark isolado.

## Arquivos e verificações

Novo algoritmo auxiliar: algoritmos/hibridos/filtragem.py. Integração opcional em limiarizacao.py, blobs.py e watershed.py. Novo executor: scripts/hibridos/avaliar_filtragem.py. Testes: scripts/testes/test_filtragem_hibridos.py. Relatórios: analise/relatorio_filtragem_hibrida.py. READMEs dos híbridos e executores atualizados.

27 testes passaram; 135 predições legadas reproduzidas (caixas e classes). As escolhas de treino e agregações do painel foram recalculadas; os hashes de origens, modelos, código e caches foram conferidos. Cada API pública reproduziu a filtragem de seu cache em um quadro real.

Saídas separadas em resultados/frame-to-frame/<algoritmo>_hibrido/diagnostico_filtragem/, incluindo PDF de duas páginas, configurações, medidas por quadro, cache e cópia do código. Rodadas e PDFs anteriores preservados.
