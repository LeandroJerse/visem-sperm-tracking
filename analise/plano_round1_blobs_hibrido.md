# Blobs híbrido: round1

Autorizado em 05/10/2026 após a reorganização do código. Começar os rounds pela geometria; esta execução termina no round1, sem vídeos de seleção ou finais.

## Evidência e hipótese

Round0: F1 OOF 0,482143; F1 externo 0,626798, TP 414, FP 274 e FN 219. O melhor clássico salvo no mesmo painel tem F1 0,679389. Pequenos externos: 0/41. A margem de seis pixels pode prejudicar o IoU; variar apenas esse parâmetro permite medir seu efeito. Não atribuir melhoria eventual à SVM isoladamente.

## Desenho congelado

Controle primeiro: margem 6; contrastes 0, 2, 4 e 8 pixels por lado. Mesma geração SimpleBlobDetector, área mínima 32 e máxima 500, mesmos filtros e pré-processamento. Atributos compactos, SVM linear C=10 e corte 1. Cada condição ajusta os pesos somente no treino. Não testar LoG/DoG ou área mínima neste round.

133 quadros de nove participantes no treino e mesmos dois folds do round0; 45 quadros externos dos participantes 12, 30 e 47, historicamente observados. O painel externo não seleciona condições. Treino, normalização e negativos seguem o protocolo atual, sem usar vídeos finais.

Cinco condições: dez ajustes de folds e cinco ajustes completos, 665 avaliações OOF. Escolha por F1 agregado de indivíduos, classes 0/2, IoU >= 0,50 e pareamento exclusivo; controle preservado em empate. Somente a escolhida é avaliada nos 45 quadros externos. Pequenos, FP/FN e diferenças por participante são obrigatórios.

## Execução e verificação

Executor: `scripts/hibridos/rounds_blobs.py`; configurações: `scripts/hibridos/plano_blobs.py`; PDF: `scripts/analise/relatorio_rounds_blobs.py`.

Pré-conferência: `.venv/Scripts/python.exe -m scripts.hibridos.rounds_blobs --conferir`. Execução: o mesmo comando sem `--conferir`. Relatório ausente: `--somente-relatorio <batch>`, sem treinar novamente.

Resultados em `resultados/frame-to-frame/blobs_hibrido/round1/<batch>/`; modelo em `algoritmos/hibridos/modelos/blobs/round1/<batch>/`. Fontes versionadas fora de resultados: `algoritmos/hibridos/historico/` e `scripts/historico/`. Planos JSON registram hashes, versões e origens.

Reproduzir F1 OOF do controle; reavaliar todas as caixas serializadas; verificar predições após recarregar o modelo; conferir originais e código; gerar PDF por código, renderizar e inspecionar todas as páginas. Encerrar após análise e documentação do round1.
