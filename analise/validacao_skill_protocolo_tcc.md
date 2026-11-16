# Skill do protocolo de execução do TCC

05/10/2026. Criada por solicitação do pesquisador para impedir a perda do
padrão de arquitetura, código, validação, testes, rounds e documentação.

## Instalação e uso

Skill instalada: [protocolo-tcc](C:/Users/leand/.codex/skills/protocolo-tcc/SKILL.md).
O [AGENTS.md](../AGENTS.md) exige sua leitura nas tarefas pertinentes do projeto.
Os metadados permitem seleção implícita; também pode ser referenciada pelo nome
`protocolo-tcc` ou pelo caminho. Não se afirma que o catálogo já carregado de
uma conversa foi atualizado imediatamente; o vínculo no AGENTS permite leitura
direta independentemente desse catálogo.

São cinco arquivos: `SKILL.md`, `agents/openai.yaml` e referências
`fontes.md`, `protocolo-tecnico.md`, `aceite.md`. O arquivo principal orienta
a etapa e as referências contêm o detalhamento. Não foram criados executores
experimentais, novos modelos ou regras numéricas de desempenho.

## Base da síntese

Foram lidos o protocolo de rodadas, estado da pesquisa, instruções do projeto,
planos e análises de blobs/watershed, código do avaliador por indivíduos,
treinamento dos híbridos, executores e testes de planos/relatórios. As fontes
e limites de reutilização constam de `references/fontes.md` da skill.

Padrões preservados: plano congelado, controles repetidos, contrastes de fatores,
mesmos dados na comparação, partições por participante, proveniência, contagens
antes das métricas, análise dos pequenos e por vídeo, PDF gerado em código e
recuperação de relatório sem repetir detecção. A arquitetura ativa mantém três
híbridos independentes em `algoritmos/hibridos/` e nomes `round0`, `round1`, etc.

Regras particulares não foram generalizadas: número de configurações, orçamento
de cinco rounds de um clássico, IDs dos folds, perda zero em diagnóstico e
quantidade de páginas. A skill não amplia autorizações nem altera métricas.

## Conferências

- Validador oficial `skill-creator/scripts/quick_validate.py`: **Skill is valid!**
  na versão preparada e na instalada. Utilizado PyYAML já disponível no cache
  local; nenhuma dependência foi adicionada ao ambiente do projeto.
- Cinco arquivos instalados idênticos aos revisados; links internos existentes;
  YAML da interface validado e vínculo no AGENTS conferido.
- Revisão independente de seis cenários: continuidade autorizada, preparação
  sem execução, falha de PDF, fatores confundidos/perda de pequenos, repetição
  de round e uso de cache para contraste.
- A revisão corrigiu: distinção entre filtro min_contrast e pré-processamento,
  reprodução com código alterado, preparação útil com linhagem pendente,
  módulos públicos versus auxiliares e gráficos de custo somente quando medido.
- Releitura independente da versão instalada confirmou as correções e não
  identificou bloqueio material nos pontos revisados.

O ensaio anterior sem a nova skill já respeitou várias regras centrais; não se
alega um ganho quantitativo comprovado de obediência. A validação foi estrutural
e por cenários textuais, não garantia de comportamento futuro. Evoluções da
skill devem responder a falhas observadas ou decisões explícitas do pesquisador.

Nenhum detector, treinamento, round ou avaliação científica foi executado para
criar a skill. Código dos algoritmos, modelos e resultados anteriores não foram
alterados nesta tarefa.
