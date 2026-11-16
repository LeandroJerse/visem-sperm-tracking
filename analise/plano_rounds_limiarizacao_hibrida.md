# Limiarização híbrida: sequência round1–round5

Autorização: em 05/10/2026, o pesquisador pediu todos os rounds da
limiarização híbrida, seguindo testes e seleção de novas configurações.
A sequência foi explicada no chat antes da execução; este documento reúne
esse desenho. Os planos executáveis de cada batch são salvos **antes** dos
respectivos treinamentos em `scripts/hibridos/limiarizacao/rodadas/` e no batch.

## Origem e hipóteses

Origem: round0, batch `batch__20261005T192847259332Z`. F1 OOF de treino
0,431539; painel exploratório 0,577859. No treino, apenas 34/93 ocorrências
pequenas têm proposta com IoU suficiente, e 25/93 são localizadas no resultado
OOF. Há 3.679 FP OOF. A ausência de caixa adequada limita o que o SVM pode fazer.

| Round | Contraste | Orçamento máximo |
|---|---|---:|
| round1 | Margem 0, 1, 2, 3, 4 e 5; demais parâmetros fixos | 6 configurações |
| round2 | Controle; área mínima 6/24; fechamento 0/5; adaptativo/Otsu, um eixo por condição | 7 configurações |
| round3 | Controle e seis combinações de atributos compactos/HOG, linear/RBF, C | 7 configurações |
| round4 | Controle e sete deslocamentos do corte SVM | 8 configurações |
| round5 | Reajuste e reprodução da configuração congelada | 1 configuração |

Cada condição faz dois ajustes de fold e um reajuste nos nove participantes.
Cada ajuste contém aceitação e classificação. Não há mineração automática
de estruturas sem anotação como negativos. A política de negativos homogêneos
e afastados é a mesma do round0.

## Seleção e limites

- Usar os mesmos 133 quadros de treino e folds por participante.
- Selecionar por F1 de indivíduos das predições fora do fold, agregando TP/FP/FN.
- Manter a configuração anterior como primeira condição; empates preservam-na.
- A condição selecionada determina a base do round seguinte. Registrar perdas
  de pequenos, classificação, FP e variação por participante, mesmo quando F1 sobe.
- Comparar apenas o selecionado nos 45 quadros externos; esses resultados
  não alteram a grade nem escolhem o modelo da rodada seguinte.
- Dados/folds já observados: não alegar validação aninhada ou teste inédito.
- Round5 reproduz round4; não é nova busca nem avaliação de vídeos finais.
- Encerrar esta sequência após os contrastes registrados, mesmo sem superioridade.

## Arquivos e conferências

Algoritmos e modelos permanecem em `algoritmos/hibridos/`. A execução reutiliza
o algoritmo existente com configurações distintas; não modifica seus módulos
nem invalida os modelos de blobs/watershed. Executores em `scripts/hibridos/`,
avaliadores e PDFs em `analise/`; artefatos por `roundN/batch__UTC`.

Testes verificam isolamento dos parâmetros, recusa de seleção externa, empates,
folds, caixas vazias e contratos de métricas. A execução verifica o controle OOF,
recarrega modelos, compara 45 predições, reavalia caixas serializadas e confere
hashes dos originais. A auditoria final reavalia todas as condições OOF.

Cada round gera seu PDF automaticamente; `--somente-relatorio` recupera uma
falha de documentação sem retreinar. PDFs existentes não são sobrescritos.
Todas as páginas são renderizadas e conferidas antes da entrega.

Comandos, usando o ambiente do projeto:

```powershell
.\.venv\Scripts\python.exe -m scripts.hibridos.rounds_limiarizacao --conferir
.\.venv\Scripts\python.exe -m scripts.hibridos.rounds_limiarizacao --todos
.\.venv\Scripts\python.exe -m scripts.hibridos.rounds_limiarizacao --round 3
.\.venv\Scripts\python.exe -m analise.auditar_rounds_limiarizacao
```

Repetir `--todos` ou `--round` cria novas tentativas; não é retomada automática.
Não execute esses comandos para simplesmente abrir ou consultar resultados.
