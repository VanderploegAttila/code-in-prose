# Code in Prose

*Prose is code. The LLM is the compiler.*

I created this repository to document my methodology for organizing my work as a software developer using AI.

## Getting started

1. Clone this repository.
2. Open it in Codex and start a new chat.
3. Ask Codex to **“Follow the instructions in [`workflows/project-initialization.md`](workflows/project-initialization.md) to set up a new project.”**

Follow the prompts.

## 1. Code is approaching prose

AI continues a trend I observed in the progression from Java to Python, bringing programming closer to ordinary written language. As the gap between code and prose narrows, so does the gap between the project manager and the developer.

**What if the project specification itself were the code?**

## 2. The level of abstraction is increasing

As AI models improve, I can trust them to handle more implementation details without explicitly specifying them.

**How much of a program must I express as concrete contracts in the specification to reliably produce the intended result?**

## 3. AI can absorb increasingly large amounts of context

The conversations that produce code contain the reasoning, decisions and alternatives that shaped its implementation.

**Why aren’t we preserving these conversations so that future AI models can understand why decisions were made?**

## Why not simply give AI a goal?

In my experience, AI is remarkably capable of achieving individual goals. The difficulty arises when those goals accumulate.

Each successive change risks undermining previous decisions or [carrying earlier mistakes forward](https://arxiv.org/abs/2610.37434). Even when individual features work, the AI can [duplicate existing logic](https://arxiv.org/abs/2609.35357) or [introduce unnecessary complexity](https://arxiv.org/abs/2603.24755). A collection of individually successful implementations does not necessarily produce a coherent system.

I expect AI to improve considerably in this respect. However, I suspect that preserving the intent and coherence of a software system as it evolves will remain a challenge, regardless of how capable AI becomes.

## Stable contracts

I start by identifying which parts of the system should be able to change independently. For each service, I include its interface in the specification, along with the behaviour other parts of the system rely on. Together, they form a contract. **The AI must ask for and receive my approval before changing that contract.**

I can treat a service as a black box. As long as its replacement honours the contract and passes the agreed tests, I can discard the implementation and have the AI rebuild it without changing anything that calls it.

## What form should a specification take?

Now that we’ve decided to create specifications, we need to figure out what form a specification should take. How do we design a specification that the AI will follow and a human can read?

This is where Code in Prose draws inspiration from functional programming and test-driven development.

For a function, I write down its interface, including any relevant dependencies, followed by a series of inputs and the outputs I expect for each. These examples are the test cases. We agree on them before the AI writes the implementation.

### The business contract and the programmer’s contract

**The business contract** defines what the application must achieve. We break business goals down into business rules. Each rule’s [acceptance scenarios](examples/README.md) serve as its integration test specifications. This allows us to agree on both the intended outcome and how we will verify it.

**The programmer’s contract** defines the functions, their interfaces and their associated unit tests. Its purpose is to encourage reuse, prevent unnecessary complexity and give the programmer control over the internal design of the application.

The function specifications follow naturally from the integration test specifications. To satisfy a business rule, the AI examines the existing functions, identifies what it can reuse or extend and proposes any additional interfaces it needs. Each proposal includes the relevant test cases.

The AI specifies every function, including private helpers, so it can rebuild the service later. For a prototype, I might approve the whole batch without reading each specification. For a core service, I might examine every interface and test case.

I can come back to those specifications later to spot overlaps and combine functions without reading the entire implementation.

**The business contract protects the intended outcome. The programmer’s contract gives us control over the quality of the design.**

## The workflow

1. **Define the business goals.** Establish what we want to achieve.
2. **Write the specification.** Agree on the rules and acceptance scenarios. I review and approve the complete function and test plan.
3. **Implement the specification.** I separately authorize the AI to write the code and tests.
4. **Review the implementation.** I review the code and the AI checks it against the specification.
5. **Resolve differences.** The AI corrects the implementation or proposes a change to the specification for my approval.
6. **Repeat** until the business goals are met.

## What I hope to achieve

One outcome I hope for is a flatter management structure with less reporting overhead. Chat transcripts record decisions and when they were made. Their timestamps give us a starting point for estimating how much time went into a task.

In principle, a manager could ask an AI **“What’s my team working on?”** The AI could answer by reading the team’s shared development conversations in GitHub, without asking developers to enter the same information into a separate project management tool.

I expect AI to enable smaller teams to accomplish work that previously required much larger teams. Reducing the overhead of coordinating that work could make those smaller teams even more efficient.

## How the work informs planning

Showing a customer the history of one item might first require several services to agree on how to identify it. The next feature can reuse that work. If I only know how long the first feature took, I may overestimate the next one.

When planning similar work, I want to be able to ask an AI five questions using the task records, conversations and timestamps.

- How much effort did a business goal require?
- How much architectural work did it trigger?
- How much time went into correcting implementation mistakes?
- How much effort went into improving the methodology itself?
- Which decisions repeatedly caused rework?

Version 2 preserves timestamps. I’ll explore how to use them to estimate effort in a later version.

## Four guiding principles

> **Minimum sufficient specification that reliably produces the intended business outcome.**

> **If a more capable model solved this differently, which decisions would still matter?**

> **Choose the level of detail for each part of the application, and revisit it as AI improves.**

> **The specification defines the decisions that require human approval to change. Everything left unspecified is within the AI's discretion during authorized implementation.**
