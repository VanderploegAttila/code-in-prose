# Client contract

`GET /materials/{id}` requires a UUID path parameter.
On success, return HTTP 200 with a JSON array containing exactly one [Material](../domain/material.md) whose ID matches the request.
Encode both `id` and `name` as required JSON strings.

```json
[{"id": "fa32de97-84ac-40ec-b382-ca790974d1f8", "name": "Wrench"}]
```

On failure, return a JSON object with a string `code` from the table and a nonblank string `message` for the caller.

| Condition | HTTP | Code |
| --- | --- | --- |
| Valid UUID with no match | 404 | `material_not_found` |
| Malformed UUID, rejected before lookup | 422 | `invalid_material_id` |
| Internal failure, with diagnostics kept private | 500 | `internal_error` |

Publish the UUID format and response schemas in OpenAPI.
