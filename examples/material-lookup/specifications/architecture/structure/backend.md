# Backend structure

The [backend](../technologies/backend.md) divides the lookup across three components.

- The [HTTP API](../../code/contracts/client.md) validates the UUID path parameter, calls the material service and translates the result into an HTTP response.
- The [material service](../../code/contracts/material-service.md) delegates the lookup to the [repository](../../code/contracts/repository.md).
- The database layer supplies the repository and maps stored rows to [Material](../../code/domain/material.md) objects. The API has no dependency on a SQLite driver.

## Application lifetime

The database layer owns the schema, packaged data and connection lifetime.
Validate the complete packaged dataset before opening the connection.
Initialize one database before serving requests and reuse it until shutdown.
Roll back failed initialization writes, stop startup on failure and close the connection on exit.
Reload the fixed IDs on each startup so [existing lookup URLs keep working](../../business/rules/persistent-identity.md).
