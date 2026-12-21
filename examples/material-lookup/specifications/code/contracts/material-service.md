# MaterialService.get_material

```python
class MaterialService:
    def __init__(self, repository: DatabaseRepository): ...

    def get_material(self, id: UUID) -> Result[list[Material], list[ErrorResult]]: ...
```

Call `get_materials_by_id(id)` on the supplied [repository](repository.md) exactly once with the requested UUID.
Return the same result object, whether the lookup succeeds or fails.

## Unit tests (2)

Construct the service with a mock [repository](repository.md) and call `get_material(id)` with a UUID.

| Test | Mock returns | Expected repository call | Expected return |
| --- | --- | --- | --- |
| 1. Found | A `Success` containing a list with the matching [Material](../domain/material.md) | `get_materials_by_id(id)` exactly once with the requested UUID | The same `Success` object |
| 2. Missing | A `Failure` containing a [flat list](../conventions/error-handling.md) with one wrapped `DomainNotFoundError` | `get_materials_by_id(id)` exactly once with the requested UUID | The same `Failure` object |
