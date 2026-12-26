# Guia técnico de execução

[README](../README.md) · [Arquitetura](arquitetura.md) · [Cobertura](cobertura.md) · [Segurança](seguranca.md) · [Execuções](execucoes.md)

Este guia concentra ambiente, comandos e CI. Execute os comandos a partir da raiz do repositório. Decisões de teste estão em [arquitetura e estratégia](arquitetura.md); resultados datados ficam no [histórico](execucoes.md).

## Ambiente e instalação

| Ferramenta | Papel |
| --- | --- |
| Python 3.12 | Runtime e ambiente virtual |
| Robot Framework 7.5 | Cenários, assertions e relatórios |
| RequestsLibrary 0.9.7 | Cliente HTTP, estendido por `SafeRequests` |
| Git e GitHub Actions | Versionamento e execução contínua |
| VS Code e RobotCode | Edição e suporte Robot, opcionais |

As dependências diretas e transitivas estão fixadas em [requirements.txt](../requirements.txt). As execuções funcionais exigem acesso ao ambiente HTTP configurado; os testes de proteção usam um servidor local.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Não é necessário ativar o venv nem alterar a política do PowerShell. Se `py` não estiver disponível, abra um terminal após instalar Python ou use o interpretador instalado:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv
```

Em Linux/macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/run_robot.py results/smoke --include smoke tests
robot_status=$?
.venv/bin/python scripts/check_artifacts.py results/smoke
gate_status=$?
printf 'Robot: %s; gate: %s\n' "$robot_status" "$gate_status"
```

Nos demais exemplos, substitua `.\.venv\Scripts\python.exe` por `.venv/bin/python`. Não encadeie o scanner com `&&`: ele deve rodar também quando os testes falharem.

Para editar no VS Code, execute `code .`, instale as [extensões recomendadas](../.vscode/extensions.json) e selecione `.venv\Scripts\python.exe` em **Python: Select Interpreter**. As [configurações do workspace](../.vscode/settings.json) já indicam esse caminho.

## Fluxo local protegido

Defina o ambiente conforme a [configuração de segurança](seguranca.md#configuração), ou use os defaults públicos de demonstração. Use o mesmo ambiente de credenciais para a execução e o scanner. Nenhum comando abaixo fornece credenciais na linha de comando.

```powershell
# Regressão da proteção: offline
.\.venv\Scripts\python.exe -m unittest discover -s security_tests -v

# Somente estrutura dos 68 casos; não valida o comportamento da API
.\.venv\Scripts\python.exe scripts/run_robot.py results/dryrun --dryrun tests
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/dryrun

# Oito caminhos básicos contra a API configurada
.\.venv\Scripts\python.exe scripts/run_robot.py results/smoke --include smoke tests
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/smoke

# Todos os 68 casos, incluindo os cenários com falhas históricas
.\.venv\Scripts\python.exe scripts/run_robot.py results/full tests
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/full
```

`run_robot.py` devolve o código do Robot; `check_artifacts.py` devolve seu próprio resultado de segurança. Em PowerShell, para guardar ambos sem perder o primeiro:

```powershell
.\.venv\Scripts\python.exe scripts/run_robot.py results/smoke --include smoke tests
$robotStatus = $LASTEXITCODE
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/smoke
$gateStatus = $LASTEXITCODE
Write-Host "Robot: $robotStatus; gate: $gateStatus"
```

Avalie os dois resultados. Um gate aprovado permite compartilhar as evidências verificadas; não aprova os testes. Um gate reprovado ou sem evidências completas impede o compartilhamento. Use diretórios distintos por execução ou remova previamente resultados antigos para evitar misturar evidências.

### Seleção por operação e tags

O wrapper repassa os argumentos seguintes ao Robot. Para selecionar uma operação, substitua `tests` pelo arquivo desejado; consulte o [mapeamento de suítes](cobertura.md#cobertura-implementada).

```powershell
# Health check
.\.venv\Scripts\python.exe scripts/run_robot.py results/health --include health tests
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/health

# Uma operação
.\.venv\Scripts\python.exe scripts/run_robot.py results/update tests/update_booking.robot
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/update
```

Os comandos para `characterization`, `validation` e `known_bug` ficam junto aos respectivos critérios no [catálogo](cobertura.md#testes-funcionais-negativos-e-caracterização). Nenhuma dessas categorias é excluída da execução completa.

## Evidências e investigação

| Arquivo em `results/<execução>/` | Uso e cuidado |
| --- | --- |
| `report.html` | Resumo, contagem e estado dos testes |
| `log.html` | Keywords, assertions, falhas e evidências HTTP sanitizadas |
| `output.xml` | Resultado estruturado para processamento |
| `console.txt` | stdout/stderr capturados; não são ecoados pelo wrapper |
| `security-fingerprints.json` | Evidência local exigida pelo gate; **não publicar** |

Abra os relatórios após o gate e investigue mensagens de falha, status e dados de teste não sensíveis. Corpos e cabeçalhos HTTP brutos são omitidos pela fronteira de proteção. Os limites dessa proteção e o tratamento dos fingerprints estão em [segurança](seguranca.md#limitações).

`results/` e `.venv/` são ignorados pelo Git. Aprovação do scanner não dispensa controle de acesso aos artefatos, e relatórios antigos não são sanitizados retroativamente.

## Integração contínua

O [workflow API tests](../.github/workflows/api-tests.yml) é acionado em push, pull request e manualmente. Os jobs são independentes, usam Ubuntu, Python 3.12, dependências fixadas e limite de dez minutos por job.

| Job | Seleção e preparação | Diretório | Artefato |
| --- | --- | --- | --- |
| Smoke | Testes de proteção offline, depois os 8 casos `smoke` | `results/smoke/` | `robot-smoke-reports` |
| Suíte completa | Os 68 casos, incluindo os smoke e `known_bug` | `results/full/` | `robot-full-reports` |

A preparação funcional depende do sucesso das etapas anteriores de cada job. O job completo não depende do resultado do job smoke. Cada execução prepara e limpa seus próprios dados.

O CI chama `scripts/run_robot.py`. O gate usa `if: always()` e o upload exige `steps.security.outcome == 'success'`. Assim, falhas funcionais continuam reprovando o job, mas seus relatórios podem ser publicados se seguros; falha do gate ou evidência ausente bloqueia o upload. São publicados apenas XML, log, report e console, com retenção de 14 dias. Os fingerprints permanecem fora do artefato.

A configuração de variáveis e secrets está em [segurança](seguranca.md#configuração). Para examinar uma execução, abra [Actions → API tests](https://github.com/deborahmancilha/robotframework-api-testing/actions/workflows/api-tests.yml), selecione o commit, confira separadamente testes, gate e upload, e consulte os artefatos disponíveis. A retenção pode ter expirado em execuções antigas.

O badge do README reflete o resultado agregado do workflow na `main`. A existência do workflow e um push bem-sucedido não comprovam uma execução remota aprovada; consulte as evidências verificadas no [histórico](execucoes.md).

## Referências de ambiente

- [Robot Framework — guia oficial](https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html)
- [RequestsLibrary — repositório oficial](https://github.com/MarketSquare/robotframework-requests)
- [GitHub Actions — projetos Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)
- [Python 3.12.10 — instalador utilizado no Windows](https://www.python.org/downloads/release/python-31210/)
