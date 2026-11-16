# Reorganização do código em 05/10/2026

Autorizada pelo pesquisador antes de iniciar o round1 do blobs híbrido.

## Organização ativa

- `algoritmos/hibridos/`: três detectores independentes, componentes e modelos.
- `scripts/hibridos/`: execução e planos dos híbridos.
- `scripts/analise/`: avaliadores, auditorias e geradores de relatórios, antes em `analise/`.
- `scripts/testes/` e testes migrados em `scripts/analise/`: testes automatizados.
- `analise/`: documentos, registros de verificação e análises produzidas.
- `resultados/`: predições, métricas, configurações, PDFs e vídeos.

## O que foi preservado e movido

Foram versionados 223 arquivos-fonte antes das alterações. Quarenta e quatro módulos foram realocados; 33 cópias `.py` existentes nos diagnósticos foram retiradas de resultados somente depois de verificar a igualdade dos bytes arquivados. Pastas `codigo/` vazias foram removidas. Nenhum `.py` permanece em `analise/` ou `resultados/`.

Versões dos algoritmos: `algoritmos/hibridos/historico/reorganizacao_20261005.zip`. Versões dos scripts: `scripts/historico/reorganizacao_20261005.zip`. O mapa completo de origens, destinos, membros dos ZIPs e hashes está em [reorganizacao_codigo_20261005.json](reorganizacao_codigo_20261005.json).

Os ZIPs históricos já presentes nos resultados clássicos foram preservados como artefatos de proveniência dos experimentos antigos; não são módulos ativos. Os novos rounds híbridos arquivam fontes exclusivamente nas pastas de código, com referências nos planos. Não foram reescritos manifestos antigos para aparentar que os experimentos já usavam os caminhos novos.

## Compatibilidade e limites

Imports e caminhos de fontes foram atualizados. A carga dos modelos continua verificando hashes. Para uma alteração de organização registrada, exige tanto a versão histórica arquivada quanto o hash da versão atual explicitamente registrada; alterações posteriores não registradas continuam sendo rejeitadas. O mapa é local e confiável, não uma assinatura criptográfica contra alteração maliciosa de todos os arquivos.

Quarenta e quatro modelos existentes foram carregados. As três famílias reproduziram exatamente as caixas e classes salvas nos 45 quadros de seus round0, totalizando 135 comparações. A pré-conferência da limiarização continua funcionando.

Foram aprovados 178 testes distintos: 79 de avaliadores/relatórios, 93 de execução/vídeos/migração e seis adicionais de arquitetura/treino. A bateria geral foi interrompida sem conclusão e não entra na contagem de testes aprovados. Não se afirma que toda a suíte do projeto foi concluída.

A skill `protocolo-tcc` foi atualizada com os destinos novos e a proibição de copiar fontes `.py` para resultados. Nenhum commit foi criado, nenhum treinamento anterior foi refeito e as imagens, anotações e vídeos originais foram preservados.

Comandos atuais usam `python -m scripts.analise.<modulo>` no lugar de `python -m analise.<modulo>`. Consulte os READMEs ativos; documentos e planos antigos podem continuar descrevendo os caminhos da época.
