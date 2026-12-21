# Use a flat list for failures

In the Python backend, this rule applies wherever an operation returns a `Result`, including private helpers and intermediate steps.

Declare the failure type as `list[ErrorResult]` and return a flat list even for one error, as in `Failure([ErrorResult(exc)])`.
This lets callers handle one error and several errors the same way.
