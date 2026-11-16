# Round0 — recuperação do Blobs

Concluído em 06/10/2026. Batch: `resultados/frame-to-frame/blobs_hibrido/round0/batch__20261006T031327884937Z`.

## Resultado

184 ajustes: 180 na validação aninhada e quatro modelos completos. A seleção
interna manteve o controle r0c01; nenhuma alternativa apresentou ganho de F1
sem perda de recall total ou dos pequenos. Não houve promoção nem exclusão.

| Configuração | F1 LOGO | Pequenos LOGO | F1 externo | Pequenos externo |
|---|---:|---:|---:|---:|
| r0c01 controle | 0,601470 | 6/93 | 0,677419 | 0/41 |
| r0c02 margem 2 | 0,179638 | 24/93 | 0,196254 | 2/41 |
| r0c03 margem 6 | 0,257629 | 75/93 | 0,299445 | 23/41 |
| r0c04 margem 10 | 0,297003 | 26/93 | 0,385027 | 10/41 |

O ganho de recuperação não virou melhora global: r0c03 apresentou 12.793 FP
internos e 2.127 externos, contra 2.076 e 269 do controle. Melhor clássico
externo s082: F1 0,679389, ligeiramente acima do controle híbrido. O painel
externo é historicamente observado e foi usado descritivamente, sem seleção.
Não se afirma superioridade estatística com esses números.

## Verificação

- 20 testes aprovados antes da execução.
- Controle reproduziu exatamente os resultados OOF e predições externas anteriores.
- 133 quadros de predições aninhadas e 405 externos serializados reavaliados.
- Modelos recarregados equivalentes em 180 inferências externas.
- Hashes de fontes e originais conferidos pelo executor.
- PDF automático de quatro páginas renderizado e inspecionado integralmente.

## Revisão humana pendente

18 recortes de nove participantes de treino, todos inicialmente pendentes.
Somente negativos explicitamente confirmados poderão entrar em mineração futura.
Possíveis indivíduos, aglomerados e casos incertos não devem ser negativos.
As decisões são exportadas em JSON; não alteram o treinamento já realizado.
O pequeno lote é diagnóstico, não garantia de resolver todos os falsos positivos.

## Arquivos implementados nesta etapa

- `scripts/hibridos/executar_round0_blobs_recuperacao.py`: execução, proveniência, comparação e revisão.
- `scripts/analise/relatorio_round0_blobs_recuperacao.py`: PDF automático com gráficos.
- `analise/plano_round0_blobs_recuperacao.md`: escopo e protocolo.
- Modelos em `algoritmos/hibridos/modelos/blobs/round0/batch__20261006T031327884937Z/`.

Próxima etapa depende da revisão dos recortes e de um plano específico para
mineração/calibração. Nenhum vídeo ou round seguinte foi executado nesta etapa.
