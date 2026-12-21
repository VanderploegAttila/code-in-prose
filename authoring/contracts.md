# Contracts

A contract describes what a caller can rely on when it uses a service or calls a function.

Before proposing a new operation, search the index by name and purpose. Check whether an existing contract meets the caller’s needs, including defaults and failure behaviour.

## Writing a contract

Start with the actual interface or function declaration. Describe the inputs, expected results, failures and relevant dependencies. Specify an internal interaction only when changing it would break a guarantee.

Give every interface and function an independently understandable contract, including private helpers and functions that delegate a single call. Index them by name and purpose. When a function defines a component boundary, write its contract once and link to it from the architecture.

Organize contracts under `code/contracts/` according to the project’s architecture. Several contracts can share a page.

## Service interface

For an HTTP operation, specify the method, path, parameters, response structure and error conditions. Link to the [domain definitions](domain.md) that give the data meaning.

```http
GET /materials/{id}
```

The [material lookup endpoint](../examples/material-lookup/specifications/code/contracts/client.md) takes a UUID. A successful request returns HTTP 200 and a JSON array containing exactly one [Material](../examples/material-lookup/specifications/code/domain/material.md) with the requested ID. A valid but unknown UUID returns 404. A malformed UUID returns 422 before lookup. Internal failures return 500 without exposing diagnostics.

## Function declaration

Use the project language’s signature. Explain any guarantees the types alone cannot express.

```python
class MaterialService:
    def __init__(self, repository: DatabaseRepository): ...

    def get_material(self, id: UUID) -> Result[list[Material], list[ErrorResult]]: ...
```

[MaterialService.get_material](../examples/material-lookup/specifications/code/contracts/material-service.md) calls the supplied [repository](../examples/material-lookup/specifications/code/contracts/repository.md) exactly once with the requested UUID. It returns the same result object on both success and failure.

## Choosing test cases

Ask what failure each proposed test would catch that existing checks would miss.

- The [restart scenario](../examples/material-lookup/specifications/business/rules/persistent-identity.md) needs the real application and database. Keep this integration test specification with its business rule.
- To check how the API maps a missing item to HTTP 404, substitute the service and inspect the response. That check cannot establish that a real lookup works after a restart.
- The function’s unit tests can substitute the repository to check the call count and the identity of the returned object. Keep these cases with the function.

Use one numbered row per approved unit test. If existing coverage is sufficient, name the relevant check and explain why no additional case is needed.

## Optional template

```markdown
# [Operation name]

[Service interface or function declaration]

[Required behaviour, dependencies, failures and observable interactions]

## Unit tests ([count])

[Common setup and dependencies to substitute]

| Case | Input | Expected result |
| --- | --- | --- |
| 1. [Case] | [Input] | [Observation] |
```

Propose changes to contracts or test scope for [user approval](../workflows/development.md#before-writing-code). Implementation requires separate authorization.
