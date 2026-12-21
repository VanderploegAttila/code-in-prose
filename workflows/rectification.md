# Rectification

You review the code for quality and clarity, even when the tests pass. The AI checks the implementation against the specification. You choose which happens first. Both reviews cover the same changes.

## Work back up the chain

| Inspect | Ask |
| --- | --- |
| Implementation and tests | Does each case check what it claims? Which expectations or side effects are undocumented? |
| Contracts and domain definitions | Do interfaces and functions preserve the agreed data, results, failures and interactions? Could an existing function do the same job? |
| Architecture and conventions | Has a responsibility crossed a boundary? Which approved rules apply here? |
| Business rules | Do acceptance scenarios exercise the real components necessary to demonstrate the outcome? Do the rules agree? |
| Original goal | Does the result achieve the outcome you agreed on? |

The AI checks for missing behaviour and behaviour you never requested. It verifies that each changed operation has a clear specification and an index entry. Once responsibilities are clear, it adds or verifies links from business rules to the operations that satisfy them.

## Resolve a difference

Ask what a future implementation must preserve. Does the specification already say so?

- **Yes.** The AI fixes the code or test implementation and leaves the agreed specification intact. For example, if the [material service](../examples/material-lookup/specifications/code/contracts/material-service.md) returns the right wrench but calls the repository twice, the contract already requires exactly one call.
- **No.** Return to the [earliest affected decision](development.md#before-writing-code). The AI proposes a change and waits for your approval before editing any agreed specification. You review the revised plan and separately authorize implementation.

When review reveals a reusable practice, the AI proposes a convention, explains where it applies and why, and records it only after you approve it. For example, if callers parse the same UUID differently, agree on the shared syntax and any caller-specific requirements before consolidating the logic. Leave incidental choices open.

After each correction, the AI reruns the affected tests, shows you the results and records unresolved differences. Repeat the affected reviews until you accept the result. The AI then starts an independent [publication preflight](publication.md#preflight).
