# Material lookup

A customer wants to check on an item they ordered.
This example follows one small part of that goal — looking up the same demo item after the application restarts.

## Follow the example

1. Start with the [customer’s goal](specifications/business/goals/investigate-material.md). The [business rule](specifications/business/rules/persistent-identity.md) turns one part of that goal into an integration test specification.
2. Read about the [technologies](specifications/architecture/technologies/backend.md) and [backend structure](specifications/architecture/structure/backend.md) to see why the application must reload the same IDs at startup.
3. The [domain definition](specifications/code/domain/material.md) explains what identifies a material. Follow that ID from the [HTTP request](specifications/code/contracts/client.md) through the [material service](specifications/code/contracts/material-service.md) to the [repository](specifications/code/contracts/repository.md).
4. Review the two unit cases in the material service contract. The [error convention](specifications/code/conventions/error-handling.md) explains the shape of a failed result.

## Try a review

Suppose the service calls the repository twice and returns the second result.
The customer might still see the right item after a restart.
Which requirement would the service violate, and which tests should catch it?

The example illustrates how to write and connect specifications.
It covers one path through the application and leaves out the executable code and tests.
