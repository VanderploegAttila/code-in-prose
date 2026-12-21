# From a goal to working software

Start with one business goal. You decide what counts as success. When you review the result, ask whether a problem calls for a fix to the code or a change to the specification.

```mermaid
flowchart TD
  G["Business goal"] --> S["AI proposes rules, contracts and tests"]
  S --> A["You approve the plan"]
  A -->|You authorize implementation| I["AI implements and runs tests"]
  I --> R{"Review the result"}
  R -->|Fix the implementation| I
  R -->|Revisit the specification| S
  R -->|You accept the result| P["Publication review"]
```

## Before writing code

1. The AI reads the [task](task-management.md), [project boundaries](project-initialization.md#discuss-the-architecture), affected specifications, callers and existing tests. It tells you which files and sections informed the plan. Resolve contradictions at the earliest affected decision.
2. Break the [goal](../authoring/business-goals.md) into [business rules](../authoring/business-rules.md). Agree on the acceptance criteria for each rule. Each acceptance scenario specifies an integration test.
3. Design the solution together. The AI [walks through a typical request](../examples/material-lookup/README.md#the-design-conversation), explains what it can reuse, challenges assumptions and recommends an approach. Discuss alternatives where a choice affects the outcome, cost or design.
4. Agree on the component boundaries. For each new or changed [contract](../authoring/contracts.md#which-functions-need-a-contract), the AI proposes the declaration, behaviour, dependencies, failures and [test cases](../authoring/contracts.md#choosing-test-cases) together. Include internal functions only where you need a specific guarantee. Identify what to observe, which components to use or substitute and where existing tests suffice.
5. You decide how much detail to review and approve the plan for contracts and tests as a whole. The AI then asks separately for permission to implement it and records both decisions in the task checkpoint.

During planning, the AI uses examples and declarations. It waits for your authorization before writing executable code, tests or prototypes.

## During implementation

The AI rechecks the plan against the current checkout and looks for existing code to reuse. During authorized implementation it can add, change or remove unspecified helpers without separate approval, documentation or index entries. If the design calls for a new boundary or an internal guarantee, pause the affected work and propose it for approval. The agreed architecture, contracts, conventions and test plan still apply.

**The AI must get your approval before changing any agreed specification.** If it sees a gap in coverage, it proposes a test and explains what it would catch. It waits for your approval before adding or dropping a case or changing its inputs, expected result or components. Unaffected work can continue.

The AI runs the application’s tests and records the results, limitations and unresolved differences.

## Review and rectification

The AI walks you through the result in chat. It follows the main path from input to outcome, covers important failures and explains any departures from the proposal. It tells you what the tests demonstrated and what remains uncertain. Keep this proportionate to the change. The explanation creates no new contract or approval step.

You review the code and the AI checks it against the specification. You choose which happens first. Complete both parts of [rectification](rectification.md) before accepting the result.

- **The implementation falls short of the specification.** The AI fixes the code or test implementation, reruns the affected tests and returns to review.
- **The specification needs to change.** Revisit the earliest affected decision. The AI proposes the change and waits for your approval before editing the specification. Review the revised plan and authorize implementation separately.
- **You accept the result.** The AI starts the independent [publication preflight](publication.md#preflight). Each [push requires separate approval](publication.md#approve-the-exact-push).

If preflight uncovers a problem with the implementation, return to review. After the merge, [verify delivery](publication.md#closure) and repeat for the next goal.
