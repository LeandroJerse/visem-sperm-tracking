# Seleção do ciclo de pequenos — 20/10/2026

> Atualização de continuidade em26/10/2026: este documento conserva o checkpoint
> da seleção em20/10. O executor antigo concluiu a seleção original do Blobs
> e cinco finais antes de parar. O índice atual usa essa seleção original,
> não o lote alternativo certificado descrito abaixo. O sexto final foi gerado
> em26/10 com replay certificado; os seis finais passaram na auditoria conjunta.
> Consulte estado_pesquisa.md e analise_paineis_pequenos_20261020.md para o fechamento.

Etapa concluída e auditada: seleção em imagens e vídeos. Vídeos finais deste ciclo ainda não iniciados.
Foram conferidos 12 painéis, 72 MP4, 2.712 imagens comparativas, 12 PDFs/72 páginas e 105.300 frames codificados nos vídeos comparativos. Os 48 testes passaram. Nenhum treinamento experimental novo: modelos completos do round4.

[Índice de vídeos, imagens e PDFs](../resultados/paineis_pequenos_20261020.html)

## Comparação nos vídeos de seleção

F1 de localização 0+2, pareamento exclusivo, IoU≥0,50. Mesmos 5.850 quadros por condição, participantes 13,29,52,54. Pequenos representam ocorrências anotadas da classe 2; não são indivíduos únicos rastreados.

| Trilha | F1 referência | F1 k1 | Candidata | F1 candidata | Pequenos referência → candidata | Escolha pela regra |
|---|---:|---:|---|---:|---|---|
| limiarizacao_classico | 0.2572 | 0.2572 | r4c01 | 0.2103 | 265/5973 → 265/5973 | frozen |
| limiarizacao_hibrido | 0.6304 | 0.5952 | r4c05 | 0.5156 | 105/5973 → 8/5973 | frozen |
| blobs_classico | 0.6694 | 0.6687 | r4c01 | 0.6694 | 571/5973 → 571/5973 | frozen |
| blobs_hibrido | 0.5392 | 0.5143 | r4c06 | 0.5330 | 417/5973 → 431/5973 | frozen |
| watershed_classico | 0.3383 | 0.3383 | r4c01 | 0.1548 | 133/5973 → 344/5973 | frozen |
| watershed_hibrido | 0.3411 | 0.3411 | r4c01 | 0.3431 | 44/5973 → 42/5973 | r4c01 |

## Interpretação

Pela regra acordada, somente r4c01 do Watershed híbrido supera estritamente os dois controles. A diferença é pequena: aproximadamente 0,20 ponto percentual de F1. Seu intervalo bootstrap exploratório de diferença inclui zero (aproximadamente −0,0027 a 0,0076), e os pequenos localizados caem 44→42. Não há demonstração de melhora expressiva ou robusta dos pequenos.
Na limiarização clássica e no Watershed clássico, recuperar mais anotações trouxe muito mais falsos positivos e reduziu o F1. Na limiarização híbrida houve perda expressiva de pequenos. No Blobs híbrido o ganho de 14 ocorrências pequenas acompanhou queda no F1 agrupado.
No Blobs clássico, r4c01 repete exatamente a referência k9: sem novas propostas, escala 1 e mesmos parâmetros/código nativo. Foi usado replay certificado das mesmas predições, com reexportação dos MP4. Não são duas execuções independentes.
Os dados são historicamente expostos; este painel é exploratório. Quatro participantes e quadros correlacionados limitam inferências. O bootstrap por participante não corrige exposição prévia nem adaptação da shortlist.

## Situação operacional e continuidade

As escolhas da tabela estão calculadas pela regra; o congelamento operacional conjunto e os vídeos finais permanecem pendentes. A execução antiga ainda calcula a condição duplicada do Blobs. A revisão automática rejeitou seu encerramento por risco de perda de estado em memória e ausência de autorização explícita para interromper processos. Foi enviada pergunta específica ao pesquisador; nenhuma interrupção foi realizada.
O substituto já está completo e auditado. Após autorização e conferência atual dos processos: encerrar exclusivamente a execução duplicada, preservar a tentativa, adotar o lote certificado no índice, congelar as seis trilhas e executar os 72 vídeos finais previstos. Não ajustar configurações pelo final.
Não iniciar dois controladores disputando resultados/paineis_pequenos_20261020.json. Se a execução antiga tiver avançado antes da retomada, conferir o estado real antes de agir.

## Evidências

- [Auditoria da etapa](auditoria_etapa_selecao_pequenos_20261020.json)
- [Auditoria dos vídeos de seleção](auditoria_selecao_pequenos_20261020.json)
- [Revisão visual](verificacao_visual_paineis_pequenos_20261020.json)
- [Execução e emenda operacional](execucao_paineis_pequenos_20261020.md)
- [Certificação do Blobs](reuso_identico_blobs_20261020.json)
