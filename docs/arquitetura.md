# Arquitetura e estratégia de teste

[README](../README.md) · [Execução](guia-tecnico.md) · [Cobertura](cobertura.md) · [Segurança](seguranca.md) · [Histórico](execucoes.md)

O projeto automatiza as oito operações da API RESTful Booker com cenários BDD em português. Demonstra desenho de testes funcionais positivos, negativos e de limites, análise de especificação e caracterização de comportamentos observados. A [API Docs](https://restful-booker.herokuapp.com/apidoc/index.html) e os critérios explícitos do [catálogo](cobertura.md) distinguem requisitos documentados de expectativas adotadas pelo projeto.

## Camadas dos recursos de reservas

| Camada / arquivo | Responsabilidade |
| --- | --- |
| `tests/*.robot` | Cenários, critérios, tags e composição Given/When/Then |
| `resources/booking.resource` | Keywords BDD, estado por teste, preparação e limpeza das reservas |
| `resources/booking_data.resource` | Payloads, cópias, filtros, datas e resultados esperados |
| `resources/booking_api.resource` | GET, POST, PUT, PATCH e DELETE; sessões exclusivas para operações protegidas |
| `resources/booking_validations.resource` | Assertions de status, JSON, campos, tipos e valores |
| `resources/auth.resource` | Credenciais configuráveis, obtenção e validação de token |
| `resources/health.resource` | Requisição do health check |
| `resources/common.resource` | Importação do cliente protegido e Collections, URL, conexão e validação de status |
| `libraries/SafeRequests.py` | Extensão da RequestsLibrary e sanitização centralizada |
| `scripts/` e `security_tests/` | Execução protegida, gate de artefatos e regressão offline de segurança |

As suítes de reservas importam `booking.resource`, que coordena os auxiliares e guarda o estado necessário no escopo do caso. Os auxiliares recebem argumentos explícitos e retornam dados ou respostas; não alteram o estado do teste nem importam a camada BDD de volta. Isso evita dependências circulares e separa intenção, requisição e assertion.

Na criação, a coordenação monta o payload, envia a requisição, registra o ID para limpeza e valida a resposta. No PATCH, o esperado é uma cópia independente dos dados originais com somente as alterações solicitadas. A separação adapta o princípio de encapsular detalhes técnicos, conhecido em Page Objects, à camada de serviços; não há UI automatizada neste repositório.

## Assertions e critérios

As validações verificam status HTTP explícitos, Content-Type, objeto JSON, presença de campos e tipos. Campos de reserva incluem nomes e datas como strings, preço inteiro, depósito booleano e `bookingdates` como objeto. O ID deve ser inteiro; a comparação dos dados completos verifica valores e persistência. Campos aninhados são identificados nas falhas, por exemplo `bookingdates.checkout`.

Uma falha de tipo informa o campo e os tipos esperado e recebido. As consultas posteriores verificam persistência, preservação dos campos omitidos e ausência após exclusão. Basic Auth e cookie de token têm cenários positivos e negativos em PUT, PATCH e DELETE.

Os testes funcionais negativos exigem rejeição conforme os critérios do catálogo. As caracterizações registram o comportamento observado, inclusive HTTP 500; sua aprovação não equivale a validação correta de entrada. As 16 falhas históricas permanecem ativas com `known_bug`, sem exclusão automática ou conversão em sucesso. Veja os [critérios e a relação entre categorias](cobertura.md#testes-funcionais-negativos-e-caracterização).

## Preparação e limpeza

Cada caso cria suas próprias reservas com nomes únicos, registra os IDs e exclui somente esses registros no teardown, inclusive após falhas de validação. O ID é registrado antes das assertions. Se a resposta não trouxer um ID utilizável, a limpeza tenta localizar exclusivamente o nome UUID do payload, inclusive após respostas de erro; não exclui reservas públicas genéricas.

Uma exclusão concluída remove o ID da lista de limpeza. Falhas de limpeza reprovam o caso e as sessões são encerradas em `FINALLY`. Operações protegidas recebem cookies por requisição; as sessões de Basic Auth não recebem o cookie de token. Preparação e limpeza continuam usando token próprio.

O ambiente público é compartilhado. Reinicializações e alterações de terceiros podem causar falhas mesmo com isolamento de dados; essa limitação deve ser considerada na investigação.

## Convenções e BDD

Os nomes das oito suítes seguem as operações da API em `snake_case`; o mapeamento completo está no [catálogo](cobertura.md#cobertura-implementada). A numeração CT01–CT68 segue a ordem lógica HealthCheck → CreateToken → GetBookingIds → GetBooking → CreateBooking → UpdateBooking → PartialUpdateBooking → DeleteBooking. A descoberta padrão do Robot segue os nomes dos arquivos: a numeração não impõe ordem nem dependência entre casos.

`Language: pt` habilita os prefixos `Dado`, `Quando`, `Então` e `E`:

```robotframework
CT01 - API deve estar disponível
    [Documentation]    Valida a disponibilidade da API Restful Booker.
    [Tags]    smoke    health

    Dado que possuo acesso à API Restful Booker
    Quando eu enviar uma requisição para o endpoint de health check
    Então a API deve retornar o status    201
```

UpdateBooking utiliza PUT completo; PartialUpdateBooking utiliza PATCH, embora alguns exemplos da API Docs mostrem PUT. DeleteBooking confirma exclusão por GET e caracteriza o status 405 na segunda exclusão. Os detalhes de cada caso e as tags ficam em `cobertura.md`.

## Decisões e limites atuais

- URL centralizada e configurável por ambiente, timeout de 30 segundos e TLS verificado.
- Sessões reutilizadas dentro dos fluxos; sessões exclusivas para operações protegidas.
- Status esperados explícitos; `/ping` e DELETE bem-sucedido usam 201 nesta API.
- Falhas funcionais e de teardown preservadas. Não há rerun para transformar falhas em aprovação; a política de retries da RequestsLibrary continua existente e não foi redesenhada.
- Proteção central de credenciais e evidências, descrita integralmente em [segurança](seguranca.md).

As assertions de campos e tipos são implementadas diretamente em keywords. **JSON Schema, validação OpenAPI e contratos dirigidos por consumidores não estão implementados**. Também não há verificação de expectativas de uma UI.

## Evoluções planejadas

JSON Schema, avaliação de OpenAPI e revisão explícita da política de retries são possibilidades para etapas separadas, sem execução nesta reorganização documental. XML, formulários, desempenho, expiração de tokens e combinações exaustivas de campos continuam fora da cobertura atual.

## Referências de estratégia

- [API RESTful Booker](https://restful-booker.herokuapp.com/)
- [Código-fonte oficial do serviço](https://github.com/mwinteringham/restful-booker)
- [ISTQB CTFL v4.0.1, seção 2.2.2 — tipos de teste](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)
