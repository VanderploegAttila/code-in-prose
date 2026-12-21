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
3. The AI looks for functions to reuse or extend. For each affected operation, it proposes the declaration, relevant services, behaviour, failures and [unit test cases](../authoring/contracts.md#choosing-test-cases) together. It identifies which components to use or substitute, what to observe and where existing tests suffice.
4. The AI presents the complete function and test plan, including what will change and how it will verify the result. You choose which specifications to examine individually. You can approve the entire batch at once. The AI then asks separately for permission to implement the plan and records both decisions in the task checkpoint.

During planning, the AI uses examples and declarations. It waits for your authorization before writing executable code, tests or prototypes.

## During implementation

The AI rechecks the plan against the current checkout. Within the agreed constraints, it chooses algorithms, local names, fixtures and assertion syntax. The plan covers private helpers too. If the AI needs an additional function, it proposes the contract and any unit cases for approval before adding it to the index and implementing it.

**The AI must get your approval before changing any agreed specification.** If it sees a gap in coverage, it proposes a test and explains what it would catch. It waits for your approval before adding or dropping a case or changing its inputs, expected result or components. Unaffected work can continue.

The AI runs the application’s tests and records the results, limitations and unresolved differences.

## Review and rectification

You review the code and the AI checks it against the specification. You choose which happens first. Complete both parts of [rectification](rectification.md) before accepting the result.

- **The implementation falls short of the specification.** The AI fixes the code or test implementation, reruns the affected tests and returns to review.
- **The specification needs to change.** Revisit the earliest affected decision. The AI proposes the change and waits for your approval before editing the specification. Review the revised plan and authorize implementation separately.
- **You accept the result.** The AI starts the independent [publication preflight](publication.md#preflight). Each [push requires separate approval](publication.md#approve-the-exact-push).

If preflight uncovers a problem with the implementation, return to review. After the merge, [verify delivery](publication.md#closure) and repeat for the next goal.
