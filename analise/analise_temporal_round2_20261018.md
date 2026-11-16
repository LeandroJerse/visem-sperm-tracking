# Análise temporal após round2

18/10/2026. Seis linhas independentes, mesmos 133 quadros de desenvolvimento,
nove participantes, F1 de localização 0/2, IoU >= 0,50 e pareamento exclusivo.
Não são resultados de vídeos finais. Predições, planos e PDFs estão ligados em
`../resultados/ciclo_temporal_20261018.html`.

| Linha | Controle k1 | Melhor observado | F1 | Delta TP / FP / FN |
|---|---:|---|---:|---|
| Limiarização clássica | 0,059867 | média alinhada k9 | 0,064237 | +14 / -19 / -14 |
| Limiarização híbrida | 0,344065 | mediana alinhada k9 | 0,350478 | +16 / -77 / -16 |
| Blobs clássico | 0,449558 | média alinhada k9 | 0,463084 | +46 / -39 / -46 |
| Blobs híbrido | 0,612920 | máximo k3 | 0,623394 | +65 / +46 / -65 |
| Watershed clássico | 0,410825 | máximo k7 | 0,435158 | +36 / -259 / -36 |
| Watershed híbrido | 0,444857 | máximo k7 | 0,464291 | +43 / -128 / -43 |

O máximo k3/k7 é a condição de continuidade de round1, não um método de
alinhamento. Não houve vantagem uniforme do fluxo óptico: ele melhorou o
Blobs clássico e a limiarização, mas não superou os máximos nos outros casos.

## Estabilidade e limitações

- Blobs clássico: oito participantes melhoraram e um empatou. Intervalo
  bootstrap pareado de 95% do delta agregado: [0,00924; 0,01853].
- Limiarização híbrida: oito melhoraram, um piorou. Intervalo do delta:
  [0,00112; 0,01181]. O ganho absoluto ainda é pequeno.
- Blobs híbrido: quatro melhoraram e cinco pioraram. O participante 60 ganhou
  0,1142 de F1, enquanto o 22 perdeu 0,0724. Intervalo do delta agregado:
  [-0,01175; 0,03310]. O maior F1 agregado não demonstra melhora consistente.
- Limiarização clássica e ambos Watershed têm intervalos do delta que incluem
  zero. A limiarização clássica continua com desempenho absoluto muito baixo.
- Os intervalos usam 2.000 réplicas por participante, seed42. Não corrigem
  seleção do maior resultado, exposição histórica ou busca adaptativa.
- A recuperação de pequenos continua insuficiente, especialmente no Blobs.
  Cobertura das propostas e F1 final são medidas distintas. Não interpretar
  ganho agregado dominado pela classe0 como resolução do problema da classe2.

## Continuação conforme plano

Round3 testa NLM temporal k3/5/7/9, mantendo k1 e as duas alternativas temporais
mais bem posicionadas em cada linha. É um contraste de redução de ruído; não
altera segmentação, geometria de caixas nem rótulos. As duas entradas finalistas
seguem para round4; os híbridos são treinados por participante, e round5 avalia
a escolha em folds externos. A shortlist já explorou estes participantes e,
portanto, a avaliação aninhada também será identificada como exploratória.

As correções na apresentação dos PDFs não alteraram predições: a seleção
aninhada será mostrada como estratégia variável por fold, e os vídeos finais
destacarão o vencedor congelado anteriormente na seleção.

Todos os PDFs de round2 foram renderizados e inspecionados integralmente.
A conferência interativa do HTML não pôde ser feita pela ferramenta, que
recusou file://; foram conferidos arquivos locais e imagens diretamente.
