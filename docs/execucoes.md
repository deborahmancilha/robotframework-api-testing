# Histórico de execuções e evidências

[README](../README.md) · [Execução](guia-tecnico.md) · [Cobertura](cobertura.md) · [Segurança](seguranca.md)

Este registro separa execução funcional, validação estrutural e verificações de proteção. Datas e escopos acompanham os resultados; configuração de CI, push e badge não substituem evidências da execução correspondente.

## 13/10/2026 — referência histórica da suíte completa

O registro anterior do projeto identifica o commit [`ffce3bf`](https://github.com/deborahmancilha/robotframework-api-testing/commit/ffce3bf) e a [execução Actions 38461637240](https://github.com/deborahmancilha/robotframework-api-testing/actions/runs/38461637240).

| Escopo funcional | Resultado histórico | Artefato registrado |
| --- | --- | --- |
| Smoke | 8 aprovados | `robot-smoke-reports` |
| Suíte completa | **68 executados: 52 aprovados, 16 falhas, nenhum ignorado** | `robot-full-reports` |

A documentação original registra publicação dos dois artefatos e validação da configuração então existente de dois jobs independentes. A retenção era de 14 dias; os downloads históricos podem não estar mais disponíveis. Esse registro não comprova a execução do gate de segurança adicionado posteriormente.

Na ampliação local da cobertura, também foram registrados 52 aprovados e 16 falhas, sem falhas de teardown, em `results/output.xml`. As oito caracterizações CT37–CT44 passaram; os testes funcionais negativos correspondentes reprovaram diante de HTTP 500. O [catálogo](cobertura.md#divergências-observadas-na-ampliação) preserva a análise por CT. A data individual dessa execução local não foi identificada no registro original; ela não deve ser tratada como execução nova.

## 26/12/2026 — validação local da etapa de segurança

A implementação de segurança foi entregue no commit [`5e90417`](https://github.com/deborahmancilha/robotframework-api-testing/commit/5e90417b2fe0ef31c48fe341335e51f8f6209761). Os XML locais de smoke e dry-run registram geração em 26/12/2026, com Robot 7.5 e Python 3.12.10 no Windows.

| Verificação | Resultado efetivamente registrado | Alcance |
| --- | --- | --- |
| Dry-run de `tests/` | 68 cenários validados, 0 falhas estruturais | Sem chamadas HTTP; não valida critérios funcionais |
| Smoke na API pública | 8 aprovados, 0 falhas, incluindo limpeza | Caminhos básicos das oito operações |
| Proteção offline | 1 teste de integração aprovado; execuções internas INFO e TRACE com 4 aprovações e 2 falhas deliberadas cada | Credenciais e tokens fictícios, servidor local, sem dependência da API pública |
| Gate de `results/security-smoke` | PASS | Console e relatórios locais verificados |
| `git diff --check` da implementação | Sem erros de whitespace | Integridade textual do diff |

Evidências locais: `results/security-dryrun/` e `results/security-smoke/`, ignoradas pelo Git. Os relatórios internos dos testes offline ficam em diretório temporário removido ao final; a referência desses testes é o resultado registrado na entrega. Os cenários de proteção e os critérios do gate estão em [segurança](seguranca.md#verificação-e-publicação).

A suíte completa funcional **não foi reexecutada nessa etapa**. Portanto, 52 aprovações e 16 falhas continuam sendo a referência histórica de 13/10/2026, não um resultado funcional novo. Dry-run e smoke aprovados não eliminam nem reclassificam as divergências históricas.

## Situação da CI com o gate de segurança

O workflow atual contém testes offline no job smoke, execução protegida nos dois jobs e upload condicionado ao gate. Essa configuração foi conferida no arquivo versionado; **a execução remota correspondente a `5e90417` não foi conferida nesta revisão documental**. Isso não significa que ela não tenha ocorrido.

Para registrar uma validação remota futura, confira o commit e a execução em [Actions](https://github.com/deborahmancilha/robotframework-api-testing/actions/workflows/api-tests.yml), e anote data, URL, resultados funcionais, resultado do gate e estado do upload de cada job. Não use apenas o badge como evidência do escopo validado.

## Revisão documental atual

Esta reorganização não altera testes nem reexecuta a API. Preserva os resultados acima e revisa navegação, comandos e coerência com o código e o workflow. As 16 falhas permanecem ativas; o catálogo é a fonte dos critérios e divergências, e este arquivo é a fonte do histórico de resultados.
