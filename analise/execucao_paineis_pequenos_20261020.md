# Continuidade autorizada: seleção e vídeos do ciclo pequenos

## Retomada autorizada em26/10/2026

O processo anterior não estava mais ativo (consulta somente leitura CIM).
Sem interrupção de processos, recuperamos17 painéis registrados; a seleção
original do Blobs foi concluída pelo executor anterior e mantida no índice.
O lote alternativo de seleção permaneceu preservado e não foi adotado.
O único painel faltante, Blobs clássico/final, foi calculado por
scripts.pequenos.paineis.reuso.continuar em
resultados/videos/blobs_pequenos/final/batch__20261026T183500052565Z.
A tentativa parcial batch__20261020T165703592555Z foi preservada.
Nenhum novo treino, mudança de configuração ou escolha por métricas finais.
Log: tmp/fechamento_paineis_20261026.log; auditoria: tmp/auditoria_final_20261026.log.
As seções seguintes preservam a sequência histórica e as pendências de20/10.

Plano: analise/plano_pequenos_20261019.md, tarefa5. Autorização explícita em
20/10/2026: seleção e vídeos, famílias separadas, controles preservados,
localização0+2, imagens e PDFs. Seguir seleção em imagens → vídeos de seleção
→ congelamento das seis trilhas → vídeos finais, sem ajuste pelo final.

Hipótese: ganhos no desenvolvimento podem não sobreviver à seleção em outros
participantes. Avaliar a shortlist fixada antes do round5, sem escolher por
seu desempenho externo aninhado. Dois controles: referência congelada anterior
e controle k1 reajustado; até três candidatas em60 imagens. Melhor candidata
segue para vídeo mesmo perdendo. Promoção exige F1 superior aos dois controles;
empate mantém referência. Até72 MP4 de seleção e72 finais,5850/5910 quadros por
condição, respectivamente. Nenhuma nova busca de hiperparâmetros.

Ruling: reutilizar modelos completos do round4 já equivalentes à shortlist,
sem repetir treinos — todos ajustados nos nove participantes de desenvolvimento.
Ruling: reaproveitar previsões da referência histórica nos mesmos quadros,
conferindo referência, modelo, configuração, anotações e métricas antes do uso;
reexportar vídeo comparativo a partir dos originais. Não alegar nova inferência
histórica. Evita carregar runtime antigo no checkout modificado.
Ruling: código novo em scripts/pequenos/paineis/ e scripts/analise/revisoes/,
preservando inventário congelado e runtime dos modelos existentes.
Ruling: continuar no checkout apenasavaliacao-deteccao; estado científico
necessário está não commitado. Não criar commits, mover dados ou limpar arquivos.

Pré-conferência: round4 fornece modelos/condições consumidos pela shortlist
do round5; painel usa esses modelos completos, nunca um modelo de fold como
modelo final. Inventário validado fornece imagens e vídeos separados por
participante; sem dados finais na escolha. Congelamento inclui hashes e
condições integrais, não somente IDs. Revisor independente ao concluir código,
conforme executing-plans; TDD aplicado às decisões e integridade do replay.

Estado: implementação e testes em andamento. Teste inicial falhou por ausência
do módulo novo, antes da implementação. Rounds anteriores não serão repetidos.

## Execução e verificações em 20/10/2026

- Pré-conferência: `preconferencia_paineis_pequenos_20261020.json`.
  Inventário, modelos completos, partições e replay conferidos nas seis trilhas.
- Equivalência de inferência: `equivalencia_paineis_pequenos_20261020.json`.
  Condições atuais equivalentes ao caminho original no quadro de desenvolvimento
  usado pelo ensaio. Isto não demonstra equivalência em toda a base.
- Revisor independente apontou caminhos de arquivo no Windows e a necessidade
  de conferir identidade dos pixels/inventários no replay. Corrigidos e
  cobertos por testes que falharam antes da implementação das verificações.
- 45 testes passaram; log `tmp/testes_paineis_final.log`. Testes de treino
  usam casos sintéticos; nenhum ajuste experimental novo neste painel.
- Primeira tentativa interrompida por criação concorrente de diretórios do
  arquivo de código no Windows. Três painéis íntegros foram auditados e
  recuperados; três tentativas sem inferência preservadas como falha.
  Evidência: `recuperacao_paineis_pequenos_20261020.json`.
- Retomada por `scripts/pequenos/paineis/execucao_segura.py`, que prepara e
  verifica os arquivos de código sequencialmente antes do executor congelado.
  Log: `tmp/execucao_paineis_pequenos_retomada.log`.
- Revisão documental: texto genérico sobre SVM estava incorreto nos clássicos.
  Teste demonstrou a ausência da distinção; gerador corrigido passou.
  Correção em `scripts/analise/revisoes/paineis/relatorio_corrigido.py`;
  aplicação em `revisar_documentacao.py`. PDFs anteriores preservados em
  `documentacao_anterior/`; cada lote registra hashes antes/depois e entradas
  inalteradas em `revisao_documental.json`. Código experimental congelado intacto.
- As 36 páginas corrigidas de seleção em imagens foram inspecionadas.
  Nenhuma candidata nova superou a referência nesse painel; isto não substitui
  a decisão baseada nos vídeos de seleção prevista no plano.

Comando de continuidade (reutiliza painéis completos registrados no índice):

```powershell
$env:TMP = Join-Path (Get-Location) 'tmp'
$env:TEMP = $env:TMP
$env:MPLCONFIGDIR = Join-Path (Get-Location) 'tmp/matplotlib'
.venv/Scripts/python.exe -m scripts.pequenos.paineis.execucao_segura
```

## Emenda operacional: condição idêntica do Blobs clássico

Durante os vídeos, confirmou-se que r4c01 é a referência temporal anterior:
k9, mediana alinhada, mesmo detector nativo, `profile=null` e escala1.
As 60 imagens de seleção já produziram igualdade de caixas/métricas. A
certificação adicional compara todos os parâmetros temporais efetivos, a
configuração nativa e os hashes históricos dos módulos clássicos, da agregação
e do adaptador `algoritmos/hibridos/comum.py`; todos coincidem.

Para evitar horas de cálculo duplicado, a emenda reutiliza as previsões
verificadas também para r4c01. Não se trata de duas execuções independentes,
nem de evidência adicional de generalização. Os MP4 de ambas são reexportados
dos pixels originais, com identidade de condição explícita. O controle k1
continua com inferência atual. Nenhum parâmetro, split ou critério muda.

Implementação isolada em `scripts/pequenos/paineis/reuso/`, sem alterar o
executor congelado nem seus arquivos históricos. Teste inicial de identidade
falhou antes da implementação; dois testes passaram: rejeição de mudanças
de configuração/híbridos e reexportação sintética de quatro frames com
inferência chamada exclusivamente para k1. O novo lote registra prova,
hashes e tempos de replay como indefinidos. A tentativa lenta permanece
preservada; só será interrompida após as outras trilhas concluírem a seleção.
O painel final usará a mesma emenda, sem leitura de suas métricas para decisão.

Comando de continuidade após adoção do lote certificado:
`.venv/Scripts/python.exe -m scripts.pequenos.paineis.reuso.continuar`.

Revisão complementar independente da emenda: nenhum achado bloqueante.
O revisor conferiu equivalência, versões de dependências, proveniência,
ausência de inferência de r4c01 e congelamento antes do final. Três testes
específicos passaram, incluindo rejeição de fonte nativa alterada. A auditoria
do lote certificado passou e suas seis páginas/12 amostras de MP4 foram
inspecionadas. Evidências em `reuso_identico_blobs_20261020.json`.

Limite de visualização automática: a ferramenta de navegador bloqueou abertura
de URL `file:`. Não foi contornado o bloqueio. A validação dos arquivos usa
decodificação completa dos MP4 no escritor, amostras de início/meio/fim na
auditoria e imagens renderizadas; não alegar reprodução interativa no navegador.
O índice e os MP4 permanecem arquivos locais acessíveis ao pesquisador.

## Bloqueio operacional após terminar a seleção

As cinco trilhas não duplicadas concluíram seleção e o Blobs certificado já
está completo, auditado e visualmente conferido. A revisão automática rejeitou
o encerramento da execução antiga, alegando risco de perder estado em memória,
ausência de autorização explícita para interromper processos e identificação
insuficiente por contagem de raízes. Foi solicitada autorização específica
ao pesquisador por pergunta assíncrona; não tratar ausência de resposta como aceite.

Conferência posterior somente leitura vinculou os codificadores FFmpeg
explicitamente aos arquivos `.partial.mp4` do lote antigo
`resultados/videos/blobs_pequenos/selecao/batch__20261020T131222379888Z`,
com processo Python trabalhador51788, controlador49284 e launcher25752.
PIDs são transitórios: conferir novamente antes de qualquer ação.
Nenhum processo foi interrompido após a rejeição.

O índice JSON ainda contém11 painéis: seis imagens e cinco vídeos. O HTML
apresenta também o Blobs certificado, totalizando12 painéis/72 vídeos calculados,
com estado de transição pendente. Não alterar o JSON enquanto o controlador
antigo puder sobrescrevê-lo. A auditoria dos seis painéis de seleção prossegue
independentemente em `tmp/auditoria_selecao_pequenos.log`.

Auditoria da seleção concluída com exit0: seis painéis de vídeos conferidos,
reconciliados com os seis de imagens. Total da etapa:72 MP4,2712 imagens,
12 PDFs/72 páginas,105300 frames codificados. Revisões visuais verificadas por
hash; execuções e PDFs desses12 lotes marcados auditados. Foram conferidas13
páginas HTML e229 links locais.48 testes passaram em
`tmp/testes_paineis_final.log`. Análise em
`analise/analise_selecao_pequenos_20261020.md`.
O índice JSON ativo permanece sem alterações para evitar concorrência com
o controlador antigo; o HTML indica seleção auditada e final pendente.
