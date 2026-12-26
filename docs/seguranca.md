# Segurança de credenciais, logs e artefatos

[README](../README.md) · [Execução](guia-tecnico.md) · [Arquitetura](arquitetura.md) · [Cobertura](cobertura.md) · [Histórico](execucoes.md)

A implementação segue a seção [Keep secrets out of the log](https://docs.robotframework.org/docs/api_testing/requests_and_responses#keep-secrets-out-of-the-log).
O escopo é a integração fixada em Robot Framework 7.5 e RequestsLibrary 0.9.7.
Configuração e proteção estão implementadas; os resultados obtidos ficam no
[histórico de execuções](execucoes.md#26122026--validação-local-da-etapa-de-segurança).

## Configuração

| Ambiente | Configuração |
| --- | --- |
| Local | Variáveis de processo `API_URL`, `API_USER`, `API_PASSWORD` |
| GitHub Actions | Repository variable `API_URL`; Actions secrets `API_USER` e `API_PASSWORD` |
| Demonstração | Sem configuração, URL e credenciais públicas documentadas do RESTful Booker |

Os valores de demonstração de [`.env.example`](../.env.example) são dados públicos de teste, não
credenciais reais. O projeto não carrega dotenv. Não versione `.env` preenchido,
não forneça senhas por `--variable` e não grave valores em scripts ou no histórico
do terminal. Em PowerShell, uma configuração interativa pode ser feita assim:

```powershell
$env:API_URL = 'https://seu-ambiente-de-teste.example'
$env:API_USER = Read-Host 'Usuario da conta de teste'
$senhaTeste = Read-Host 'Senha da conta de teste' -AsSecureString
$env:API_PASSWORD = [System.Net.NetworkCredential]::new('', $senhaTeste).Password
try {
    .\.venv\Scripts\python.exe scripts/run_robot.py results/smoke --include smoke tests
    .\.venv\Scripts\python.exe scripts/check_artifacts.py results/smoke
} finally {
    Remove-Item Env:API_PASSWORD
    Remove-Item Env:API_USER
    Remove-Item Env:API_URL
    Remove-Variable senhaTeste
}
```

Para usar outro ambiente no Actions, configure os três campos em Settings →
Secrets and variables → Actions. Configure ambos os secrets juntos. Valores
ausentes usam os defaults públicos; pull requests de forks normalmente não
recebem secrets. Use somente contas e dados de teste com privilégios mínimos.

`API_URL` define a URL base; sem configuração, o projeto usa o serviço público
RESTful Booker. `API_USER` e `API_PASSWORD` definem as credenciais, com fallback
para os dados públicos de demonstração. Não misture credenciais reais com esses
defaults. O exemplo interativo acima não exibe a senha; mantenha o mesmo ambiente
até concluir o scanner, que também usa essas variáveis como evidência independente.

## Fronteira de proteção

`common.resource` importa `libraries/SafeRequests.py`, uma extensão da
RequestsLibrary. Ela preserva seus keywords, as sessões, TLS, timeout e política
de retries existentes. Não há alteração em JSON Schema ou retries nesta etapa.

`AUTH_PASSWORD` usa `Secret` do Robot 7.5. A RequestsLibrary 0.9.7 não desembrulha
esse tipo automaticamente: o payload de login e a lista de Basic Auth usam
`.value`. Cookies contendo `Secret` são desembrulhados na fronteira Python.
Isso foi verificado contra um servidor local que exige os valores reais no
JSON, no cookie e no cabeçalho Basic. Apenas marcar a senha como `Secret` não
protegeria o corpo HTTP nem os tokens posteriores.

Tokens inválidos dos cenários negativos são gerados dentro da biblioteca e
retornados como `Secret`, evitando um argumento em texto aberto antes do registro
de proteção em TRACE. Valores de cookies de qualquer nome, tanto de sessão quanto
de resposta, também são registrados para sanitização.

As exposições identificadas foram: argumentos e atribuições do Robot, payload
de `/auth`, corpo retornado com token, validações de dicionários, preparação de
cookies, lista de Basic Auth, cabeçalhos e corpos registrados pela RequestsLibrary,
mensagens de exceção e mensagens agregadas de falha nos relatórios e no console.

Durante toda requisição HTTP, o nível é temporariamente `NONE` e restaurado em
`finally`, inclusive em falhas de transporte. O corpo e os headers HTTP brutos
são omitidos para todas as operações, incluindo as protegidas e a limpeza.
Depois da restauração, fica uma evidência como:

```text
HTTP POST /auth -> 200; sensitive headers/body omitted
HTTP PUT /booking/123 -> 200; sensitive headers/body omitted
HTTP DELETE /booking/123 -> 403; sensitive headers/body omitted
Authentication rejected: [REDACTED]
```

Os exemplos acima são ilustrativos e não contêm tokens nem credenciais. A
mensagem de falha sanitizada continua sendo uma falha; a proteção não altera
assertions para aprovar autenticações rejeitadas.

Um listener da biblioteca sanitiza mensagens, argumentos registrados e falhas
antes de sua escrita pelo Robot. Registra em memória os valores configurados,
as formas escapadas e o Basic em Base64; coleta tokens e campos sensíveis da
resposta antes do retorno ao Robot. Valores rotulados em dicionários e mensagens
também são protegidos. Não modifica os objetos de resposta utilizados nas
assertions. Status, critérios funcionais e resultados de falha são preservados.

## Verificação e publicação

Os [comandos de testes offline, dry-run, smoke e gate](guia-tecnico.md#fluxo-local-protegido)
ficam no guia de execução. A implementação dos testes está em
[`security_tests/test_protection.py`](../security_tests/test_protection.py).

Os testes offline verificam login positivo e negativo, PUT/PATCH/DELETE com token
e Basic, corpo malformado, rejeições 403, cookie de resposta, restauração de nível
após erro de transporte e falhas de assertion. Duas falhas deliberadas em cada
execução interna precisam continuar como falhas. Verificam independentemente
os valores fictícios, inclusive o Base64, no XML, HTML e console. Inserem vazamentos
em cada superfície e em um bloco HTML comprimido para confirmar o bloqueio;
evidência de segurança ausente também precisa reprovar.

Os casos incluem token inválido protegido como `Secret` e leitura do cookie da
resposta pelo Robot. O teste externo exige exatamente as duas falhas internas
deliberadas; não depende do sucesso da autenticação para verificar a proteção.

[`scripts/run_robot.py`](../scripts/run_robot.py) captura stdout/stderr em `console.txt` e preserva o código
de saída do Robot. O listener grava `security-fingerprints.json` com comprimento,
SHA-256 e checksum dos valores conhecidos, sem os valores em texto. O scanner
exige XML, HTML, console e fingerprints; procura os valores por fingerprint,
incluindo HTML desescapado e blocos zlib/Base64. Também verifica as credenciais
do ambiente independentemente do registro da execução. Informa somente PASS/FAIL,
sem imprimir correspondências. O checksum é apenas um filtro de desempenho;
a decisão exige comparação do SHA-256 completo. A implementação do scanner está
em [`scripts/check_artifacts.py`](../scripts/check_artifacts.py).

Em ambos os jobs, a etapa de segurança usa `always()` e a publicação exige
`steps.security.outcome == 'success'`. Uma falha funcional continua reprovando o
job, mas relatórios seguros podem ser publicados. Uma falha de segurança ou
evidência ausente reprova o job e impede o upload. São publicados somente XML,
log, report e console, nunca o registro de fingerprints.

Localmente, o wrapper não chama o scanner automaticamente: execute os dois
comandos, confira os dois códigos de saída e não compartilhe artefatos de uma
execução reprovada pelo gate. No CI, o workflow realiza esse encadeamento; sua
estrutura e condições estão no [guia técnico](guia-tecnico.md#integração-contínua).

## Limitações

Esta proteção cobre o fluxo do projeto e a integração fixada nas versões acima.
Não é um detector universal de segredos desconhecidos ou de todas as codificações.
Não use `Log To Console`, `print`, debug de socket, bibliotecas externas ou outros
listeners para imprimir segredos: essas saídas podem contornar o listener. O
wrapper evita ecoar o console capturado no CI e o gate bloqueia valores já
registrados, mas não desfaz uma divulgação externa já ocorrida.

Os fingerprints são evidência local sensível: valores de baixa entropia podem
ser adivinhados por comparação de hashes. Eles ficam em `results/`, ignorada,
e não são publicados. Proteja também a máquina, o ambiente de processo e os
relatórios locais. Atualizações do Robot ou RequestsLibrary exigem revalidar o
listener e o método interno `_common_request`. O gate falha fechado se uma
execução interrompida não gerar evidências completas. Relatórios de execuções
anteriores não são sanitizados retroativamente.

