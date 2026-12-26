# RESTful Booker · Automação de testes de API

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Robot Framework](https://img.shields.io/badge/Robot_Framework-7.5-00C0B5?logo=robotframework&logoColor=white)
![RequestsLibrary](https://img.shields.io/badge/RequestsLibrary-0.9.7-005571)
[![API tests](https://github.com/deborahmancilha/robotframework-api-testing/actions/workflows/api-tests.yml/badge.svg?branch=main)](https://github.com/deborahmancilha/robotframework-api-testing/actions/workflows/api-tests.yml)

## Objetivo e autoria

Projeto pessoal de **Deborah Mancilha**, voltado a demonstrar competências de QA/SDET na automação da [API RESTful Booker](https://restful-booker.herokuapp.com/): desenho de cenários, assertions, gestão de dados, análise de divergências e evidências seguras.

**Stack:** Python 3.12, Robot Framework 7.5, RequestsLibrary 0.9.7 e GitHub Actions. Versões fixadas em [requirements.txt](requirements.txt).

| Cenários de API | Operações | Smoke |
| :---: | :---: | :---: |
| **68** | **8** | **8** |

## Destaques técnicos

- **BDD em português:** cenários legíveis e recursos separados para dados, HTTP e validações.
- **Assertions funcionais:** status, campos e tipos JSON, persistência e preservação dos campos omitidos no PATCH.
- **Isolamento:** reservas próprias com nomes únicos e limpeza no teardown, inclusive após falhas.
- **Análise crítica:** testes funcionais negativos e caracterização separados; divergências continuam reprovando a suíte.
- **CI:** jobs independentes de smoke e suíte completa, com publicação condicionada ao gate de segurança.
- **Credenciais e logs:** ambiente configurável, `Secret`, fronteira HTTP protegida e testes offline de vazamento.

## Cobertura por operação

| Operação | Casos | Smoke |
| --- | ---: | --- |
| HealthCheck | 1 | CT01 |
| CreateToken | 5 | CT02 |
| GetBookingIds | 9 | CT07 |
| GetBooking | 2 | CT16 |
| CreateBooking | 27 | CT18 |
| UpdateBooking | 8 | CT45 |
| PartialUpdateBooking | 10 | CT53 |
| DeleteBooking | 6 | CT63 |

Critérios, endpoints, tags e divergências estão no [catálogo dos 68 cenários](docs/cobertura.md).

## Resultados e divergências conhecidas

| Data e escopo | Resultado registrado |
| --- | --- |
| **13/10/2026 · CI histórica**, commit `ffce3bf` | Smoke: 8 aprovados. Suíte completa: **52 aprovados e 16 falhas** |
| **26/12/2026 · etapa de segurança, local**, entregue em `5e90417` | Dry-run: 68 cenários validados estruturalmente; smoke: 8 aprovados; testes offline e gate aprovados |

Dry-run não executa os critérios funcionais. A suíte completa real não foi reexecutada na etapa de segurança. As 16 falhas históricas permanecem rastreáveis e ativas; smoke aprovado não comprova a correção de toda a API. A execução remota do workflow com o novo gate não foi conferida nesta revisão documental.

Veja o [histórico e o alcance das evidências](docs/execucoes.md) e as [divergências por CT](docs/cobertura.md#divergências-observadas-na-ampliação). O badge indica o estado do workflow na `main`, sem substituir esses registros datados.

## Guia rápido de execução segura

Na raiz do projeto, com **Python 3.12** e Git instalados, use PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Proteção offline: não depende da API pública
.\.venv\Scripts\python.exe -m unittest discover -s security_tests -v

# Smoke e verificação dos relatórios, mesmo se os testes falharem
.\.venv\Scripts\python.exe scripts/run_robot.py results/smoke --include smoke tests
.\.venv\Scripts\python.exe scripts/check_artifacts.py results/smoke
```

Sem configuração, são usados a API pública e seus dados de demonstração, que são dados de teste. Para outro ambiente, configure `API_URL`, `API_USER` e `API_PASSWORD` conforme o [guia de segurança](docs/seguranca.md#configuração). `.env` não é carregado automaticamente; não versione arquivos preenchidos nem forneça segredos pela linha de comando.

O wrapper captura o console e preserva o código de saída do Robot. O scanner tem resultado independente: **gate aprovado não transforma falhas funcionais em sucesso**. Compartilhe `report.html`, `log.html`, `output.xml` e `console.txt` somente após o gate; não publique os fingerprints. Para suíte completa, dry-run, Linux/macOS e análise dos resultados, consulte o [guia técnico](docs/guia-tecnico.md).

## Estrutura e documentação

```text
├── tests/           # 68 cenários de API
├── resources/       # BDD, dados, HTTP e assertions
├── libraries/       # Fronteira HTTP e sanitização
├── security_tests/  # Verificações offline
├── scripts/         # Execução e gate de artefatos
├── .github/workflows/
├── docs/            # Documentação aprofundada
└── results/         # Evidências locais, ignoradas pelo Git
```

| Documento | Conteúdo |
| --- | --- |
| [Guia técnico](docs/guia-tecnico.md) | Ambiente, comandos protegidos, relatórios e CI |
| [Arquitetura e estratégia](docs/arquitetura.md) | Camadas, assertions, isolamento, decisões e próximos passos |
| [Catálogo de cobertura](docs/cobertura.md) | Os 68 CTs, critérios, tags e divergências |
| [Segurança](docs/seguranca.md) | Configuração, fronteira de proteção, testes, gate e limitações |
| [Histórico de execuções](docs/execucoes.md) | Datas, escopo e rastreabilidade dos resultados |

JSON Schema, OpenAPI e revisão da política de retries ficam para etapas futuras; não fazem parte da cobertura implementada.