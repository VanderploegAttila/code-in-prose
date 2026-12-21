# Architecture

A developer should be able to work on one component without reading a neighbouring component’s private functions.

## Technologies

Record which technologies the project uses, what each one does and why it was chosen. Include constraints that affect how the system works.

The [material lookup service](../examples/material-lookup/specifications/architecture/technologies/backend.md) runs on Python 3.13, exposes an HTTP API through FastAPI and stores demo data in an in-memory SQLite database. The database disappears at shutdown. To [keep existing lookup URLs working](../examples/material-lookup/specifications/business/rules/persistent-identity.md), the database layer [reloads the same item IDs at startup](../examples/material-lookup/specifications/architecture/structure/backend.md#application-lifetime).

## Structure

Identify the components, the responsibilities each owns and how they depend on one another. Link each boundary to its [contract](README.md#3-code-specifications). Keep interface declarations, [domain definitions](domain.md) and unit test cases in the code specifications.

| Component | Responsibility | Contract |
| --- | --- | --- |
| API | Validate the request and translate the lookup result into an HTTP response. | [Client contract](../examples/material-lookup/specifications/code/contracts/client.md) |
| Material service | Delegate the lookup to the repository. | [MaterialService.get_material](../examples/material-lookup/specifications/code/contracts/material-service.md) |
| Database layer | Load the data, manage the connection and retrieve the requested item. | [Repository contract](../examples/material-lookup/specifications/code/contracts/repository.md) |

The material service depends on the repository contract. Only the database layer needs to know how to query SQLite.

## Organizing architectural specifications

| Organize by | Useful when | First page |
| --- | --- | --- |
| Concern | Several components share decisions | Data ownership, failure handling or deployment |
| Component | Teams or services have clear boundaries | One component’s responsibilities and links to its contracts |
| Blueprint with links | Readers need a map before detail | System overview linking to the individual decisions |

A project may combine these approaches. Record each decision once and link to it from the other views. Revisit the layout as the project evolves.

## Check the decision

Could a developer replace a component using the architectural description and linked contracts? Check that callers can handle both success and failure without knowing the implementation.

Ask before changing an approved technology, responsibility or boundary.
