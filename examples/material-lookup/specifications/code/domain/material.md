# Material

A material represents one physical item.

```python
@dataclass
class Material:
    id: UUID
    name: str
```

The fixed UUIDv4 identifies the item uniquely.
The name describes the item and may be shared by different items.
