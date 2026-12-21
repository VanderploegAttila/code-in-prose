# Writing specifications

The **application specification** is the growing collection of decisions, contracts and test cases from which the AI builds the application and its tests. **Changing an agreed decision in any of the three categories requires human approval.**

## How the specifications fit together

### 1. Business specifications

Business specifications define what the application must accomplish and how we will verify it.

Break a [business goal](business-goals.md) down into [business rules](business-rules.md). Check related rules for contradictions. Keep each rule with its acceptance criteria and scenarios. **Each acceptance scenario is an integration test specification.**

For example, a customer wants to [investigate an item they ordered](../examples/material-lookup/specifications/business/goals/investigate-material.md). One rule is that [the same ID must still identify that item after a restart](../examples/material-lookup/specifications/business/rules/persistent-identity.md). Look up a known wrench, restart the application and repeat the request. Both responses must identify the original wrench.

### 2. Architectural specifications

[Architectural specifications](architecture.md) describe how the system is organized. Record which **technologies** the project uses and why. Describe its **structure** by identifying the components, their responsibilities and their dependencies.

In the [material lookup example](../examples/material-lookup/specifications/architecture/technologies/backend.md), the API uses FastAPI and the database layer initializes an in-memory SQLite database. The restart test must exercise both the lookup endpoint and database initialization. A mock that returns the wrench twice would miss a failure to reload its ID.

[Structure](../examples/material-lookup/specifications/architecture/structure/backend.md) identifies where components interact. Link each boundary to the contract its callers rely on.

### 3. Code specifications

Code specifications define the building blocks and practices the AI must use when writing the implementation.

| Specification | What to record | Worked example |
| --- | --- | --- |
| [Domain](domain.md) | Shared concepts, data structures and their meaning | [A material represents one physical item](../examples/material-lookup/specifications/code/domain/material.md) |
| [Contracts](contracts.md) | Interface and function declarations, inputs, outputs, failures, dependencies and required behaviour | [Client](../examples/material-lookup/specifications/code/contracts/client.md) · [Repository](../examples/material-lookup/specifications/code/contracts/repository.md) · [MaterialService.get_material](../examples/material-lookup/specifications/code/contracts/material-service.md) |
| [Coding conventions](coding-conventions.md) | What practice to follow, where it applies and why | [A flat list of errors](../examples/material-lookup/specifications/code/conventions/error-handling.md) |

A **contract** describes what a caller can rely on. Both a request to `GET /materials/{id}` and a call to `MaterialService.get_material` have contracts. If a function itself defines an interface between components, specify it once and link to that contract from the architecture.

Inside a component, [specify a function only when its contract matters](contracts.md#which-functions-need-a-contract). Agree on that function and its [unit test cases](contracts.md#choosing-test-cases) together. The AI can explain the rest of the design in conversation.

## Directory structure

Use this as a starting point for the application repository.

```text
specifications/
├── business/
│   ├── goals/
│   └── rules/
├── architecture/
│   ├── technologies/
│   └── structure/
└── code/
    ├── domain/
    ├── contracts/
    └── conventions/
```

Keep boundary contracts and any selected internal function contracts together under `code/contracts/`. Let the architecture of the project determine how to organize them. A small application might use a single file. A larger one might group contracts by component.

Keep integration test specifications with their business rules and unit test specifications with their functions.

## What the AI can decide

You can [approve the complete contract and test plan as a batch](../workflows/development.md#before-writing-code). The plan may need no new internal contracts. You authorize implementation separately.

For example, the API relies on the `MaterialService.get_material` contract. The service must call the repository exactly once and return the same result object. Within the database layer, the AI can introduce, combine or remove helpers for mapping rows without separate specifications or index entries.

## Finding the right contract

Use ordinary Markdown, relative links and the same names as the code. Keep a short index in the application’s `docs/README.md`. Link goals to rules, follow the project’s chosen architecture layout, index contracts by interface or qualified function name and purpose, and group conventions by scope.

A rule can stand on its own before any function exists. During [rectification](../workflows/rectification.md), add or verify links from the rule to the contracts that satisfy it. Search for other callers and affected rules. Check the implementation against the tests, contracts, rules and original goal.

A task records the work. Keep the decisions that must outlive it in the application specification.
