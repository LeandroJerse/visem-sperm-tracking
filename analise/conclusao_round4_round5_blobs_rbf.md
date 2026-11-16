# Blobs: avaliação do SVM RBF nos rounds 4 e 5

## Round4: executado e conferido

Batch: `resultados/frame-to-frame/blobs_hibrido/round4/batch__20261006T133022079644Z`.
Plano anterior à execução: `analise/plano_round4_round5_blobs_rbf.md`.

Foram concluídos 38 ajustes de pipeline, em 133 quadros de nove participantes.
O controle e o controle linear reproduziram exatamente as métricas do round3.
Todas as alternativas preservam as detecções da base. A escolha por LOGO reteve
`r4c01`: nenhuma alternativa elevou F1 sem perda de recall total/pequenos.

| Condição | F1 indivíduos | TP | FP | FN | Pequenos localizados | Erros 0/2 |
|---|---:|---:|---:|---:|---:|---:|
| Base r4c01 | 0,601470 | 2168 | 2076 | 797 | 6/93 | 6 |
| Linear/HOG, corte 1,5 | 0,428304 | 2288 | 5431 | 677 | 41/93 | 26 |
| RBF compacto, corte 0 | 0,229590 | 2337 | 15056 | 628 | 77/93 | 27 |
| RBF compacto, corte 0,5 | 0,288758 | 2331 | 10849 | 634 | 75/93 | 27 |
| RBF compacto, corte 1 | 0,393887 | 2281 | 6336 | 684 | 49/93 | 9 |
| RBF HOG, corte 0 | 0,261742 | 2335 | 12542 | 630 | 76/93 | 75 |
| RBF HOG, corte 0,5 | 0,362723 | 2310 | 7462 | 655 | 54/93 | 52 |
| RBF HOG, corte 1 | 0,485573 | 2255 | 4068 | 710 | 25/93 | 25 |

O melhor F1 entre os RBF adiciona 87 TP e 1992 FP à base: cerca de 22,9 FP
adicionais por TP adicional. O compacto com corte 0 recupera mais pequenos,
mas adiciona 12980 FP para 169 TP adicionais. A limitação observada permanece
na rejeição de artefatos. Isso não demonstra que todo SVM RBF seja inadequado;
refere-se à representação, propostas e grade finita avaliadas.

O F1 do RBF/HOG com corte 1 caiu em todos os nove participantes, não apenas
na soma global. As diferenças variam aproximadamente de -0,040 (participante
60) a -0,190 (22 e 35). Esse é um contraste descritivo pareado; não foi feito
teste de significância e os nove participantes não representam toda a população.

PDF de quatro páginas renderizado e inspecionado integralmente; 1109 imagens
geradas das predições salvas, reabertas e conferidas pixel a pixel. Conferência
visual adicional: `imagens/oof/r4c04/11_frame_100/comparacao.png`.
Registro de conferência: `revisao_relatorio.json` no batch.

Trocas entre 0 e 2 continuam como acertos de localização e erros de classificação.
No RBF/HOG com corte 1, os 25 pequenos pareados receberam classe 0. No compacto
com corte 0, 53 dos 77 pequenos receberam classe 2 e 24 receberam classe 0.
Há, portanto, diferença entre recuperar pequenos e reconhecer sua classe.

No painel externo, somente a base escolhida foi avaliada: F1 0,677419, TP 462,
FP 269, FN 171, pequenos 0/41. O clássico s082 tem F1 0,679389 nesse mesmo
painel. O híbrido não demonstrou superioridade sobre essa referência. O painel
já foi observado historicamente e não constitui teste inédito.

### Tentativa interrompida

O batch `batch__20261006T132541700395Z` foi preservado após 11 ajustes.
Uma comparação exata de escores detectou diferença máxima de 4,44e-16, embora
caixas e classes fossem iguais. A repetição mantém comparação exata de caixas
e classes, usando tolerância absoluta/relativa de 1e-12 apenas nos escores.
Não houve alteração da grade, dos cortes ou das regras de avaliação. Sete
testes relevantes passaram após a correção; a suíte de 31 havia passado antes.

## Round5: executado e conferido

Batch: `resultados/frame-to-frame/blobs_hibrido/round5/batch__20261006T133355275814Z`.
Foram concluídos os 135 ajustes reais de pipeline previstos. Nas nove divisões
externas da validação aninhada, a seleção interna escolheu `r5c01`, a base.
Os resultados LOGO finais reproduziram exatamente as configurações correspondentes
do round4, e a checagem externa reproduziu as predições originais do controle.

A avaliação da regra aninhada resultou em TP 2168, FP 2076, FN 797,
precisão 0,510839, recall 0,731197 e F1 0,601470; pequenos 6/93. As seis
trocas 2→0 são TP de localização e erros de classificação. Nenhum ganho sobre
a base foi demonstrado. Foram conferidas 7980 preservações das detecções-base.

PDF de quatro páginas renderizado e inspecionado integralmente; 1109 imagens
geradas, reabertas e conferidas pixel a pixel. Conferência visual adicional:
`imagens/oof/r5c04/11_frame_900/comparacao.png`. Auditoria no arquivo
`revisao_relatorio.json`. Todos os originais e as entradas mantiveram seus hashes.

Os modelos completos RBF do round4 foram reaproveitados por hash. A grade não
foi ampliada, e nenhum modelo alternativo foi escolhido pelo painel externo.
Foram usados 173 ajustes nas tentativas concluídas dos rounds4/5, além dos
11 da tentativa interrompida do round4, preservada para rastreabilidade.

### Decisão sobre seleção e vídeos

`advance_to_videos=false`. A condição necessária de melhora interna falhou.
Assim, esta autorização condicional não motivou novas execuções de vídeos de
seleção nem finais. Nenhum modelo foi promovido ou substituiu o anterior.

Isso não equivale a aceitar o desempenho atual: a base perde 87 dos 93 pequenos
no LOGO e todos os 41 do painel externo. O RBF amplia a recuperação, mas ainda
aceita artefatos demais. O objetivo de melhorar significativamente a detecção
permanece não atingido, embora o ciclo de testes até round5 esteja concluído.

### Próxima hipótese, ainda não executada

Antes de aumentar outra grade de cortes, investigar os erros de aceitação com
uma revisão humana estratificada: exemplos recuperados verdadeiros e artefatos
parecidos, distribuídos por participante, tamanho e margem do SVM. A revisão
de 16 negativos do ciclo anterior não resolveu o problema e não justifica supor
que simplesmente acrescentar mais negativos bastará. Uma nova etapa deve
delimitar rótulos, representatividade e possíveis atributos de contexto antes
de treinar, mantendo a separação por participante e a avaliação sem trocar 0/2
por erros de localização. Não foi aberta nova rodada ou revisão nesta etapa.
