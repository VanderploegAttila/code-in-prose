# Domain definitions

A domain definition explains what a concept means wherever the application uses it. Before introducing a term, check whether an existing definition already describes the same thing.

## What to record

Start with one sentence explaining what the concept represents. For a data structure, include its declaration in the project language. Explain what the types leave open, such as how to identify an item, which values may repeat and what must remain stable.

## Example

A customer orders three identical wrenches on one order line. How many materials does that represent?

In the [material lookup example](../examples/material-lookup/specifications/code/domain/material.md), a `Material` represents one physical item.

```python
@dataclass
class Material:
    id: UUID
    name: str
```

There are three materials. All three can have the name `Wrench`. Each has its own fixed UUIDv4, so a caller can distinguish them even when their names match.

## Where the definition belongs

Keep the shared definition in `specifications/code/domain/`. Link to it from each [contract](contracts.md) that uses it.

The domain defines what a material is. The [client contract](../examples/material-lookup/specifications/code/contracts/client.md) defines how the API returns one. The [business rule](../examples/material-lookup/specifications/business/rules/persistent-identity.md) says the same ID must still retrieve the same item after a restart.
