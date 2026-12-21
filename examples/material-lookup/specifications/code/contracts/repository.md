# Repository contract

The [material service](material-service.md) requests a lookup by UUID through this interface.

```python
class DatabaseRepository(Protocol):
    def get_materials_by_id(self, id: UUID) -> Result[list[Material], list[ErrorResult]]: ...
```

Success contains a list of exactly one matching [Material](../domain/material.md).
An absent item returns `Failure([ErrorResult(DomainNotFoundError())])`, which the [API](client.md) translates to 404.
Other lookup failures follow the [failure convention](../conventions/error-handling.md) and map to 500.
