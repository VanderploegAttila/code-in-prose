# Coding conventions

Keep the smallest reusable decision that explains what to do, where it applies and why. Include an example when two reasonable interpretations would produce different code.

## Example

In the Python backend, operations that return a `Result` use a flat list of errors, even for a single failure. This lets a caller handle one or several errors uniformly. The [worked convention](../examples/material-lookup/specifications/code/conventions/error-handling.md) shows the type and the one-error case.

## When a review leads to a convention

A request to rename an unclear variable may be local to one function. If a reviewer repeatedly has to explain which identifiers represent physical items, propose a naming rule for that domain. Ask where it applies and what confusion it prevents. Record the rule only after approval.

A requirement that changes the result seen by a caller belongs in the relevant contract. Link the convention where it helps explain how the team implements that contract.
