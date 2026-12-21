# Material lookup

A customer wants to check on an item they ordered.
This example follows one small part of that goal — looking up the same demo item after the application restarts.

## Follow the example

1. Start with the [customer’s goal](specifications/business/goals/investigate-material.md). The [business rule](specifications/business/rules/persistent-identity.md) turns one part of that goal into an integration test specification.
2. Read about the [technologies](specifications/architecture/technologies/backend.md) and [backend structure](specifications/architecture/structure/backend.md) to see why the application must reload the same IDs at startup.
3. The [domain definition](specifications/code/domain/material.md) explains what identifies a material. Follow that ID from the [HTTP request](specifications/code/contracts/client.md) through the [material service](specifications/code/contracts/material-service.md) to the [repository](specifications/code/contracts/repository.md).
4. Review the two unit cases in the material service contract. The [error convention](specifications/code/conventions/error-handling.md) explains the shape of a failed result.

## The design conversation

Here’s how the AI might discuss this change with you.

**Before implementation**

> We could keep the database on disk or reload the demo data with fixed IDs at startup. I’d reload it. That keeps the database in memory and lets us reuse the lookup by UUID. We’d lose any edits made during the demo when the app restarts. Do those edits need to survive too?

Suppose you confirm that the demo only needs the packaged data and approve the plan. After you authorize implementation, the AI builds it and runs the agreed tests.

**After implementation**

> At startup, the database layer validates the demo data and loads the fixed IDs. When you request a wrench, the API checks the UUID and the material service asks the repository for it once. The repository converts the row into a material, so the service never sees SQLite rows. A missing item comes back as a 404.
>
> I kept the proposed design. The restart test retrieved the same wrench by ID both times. The two service tests checked that the service made one lookup and passed the result through on success and failure. That tells us the packaged IDs are stable. Any edits made during the demo still disappear on restart.

The lookup crosses a component boundary, so its contract matters. The repository can use a helper to convert the row or do the conversion inline. Either choice is open to the AI.

## Try a review

Suppose the service calls the repository twice and returns the second result.
The customer might still see the right item after a restart.
Which requirement would the service violate, and which tests should catch it?

This walkthrough is illustrative. It includes the specifications and a sample conversation. No executable application or tests are included.
