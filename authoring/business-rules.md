# Business rules and acceptance scenarios

State the condition the system must satisfy. Give the reader an observable way to judge it. Keep the rule, acceptance criteria and scenarios together.

An illustration helps people discuss a rule. An **acceptance scenario is an integration test specification**. It identifies the starting state, the action and an outcome precise enough to design the test. Gather any missing facts before treating an illustration as a test case.

## Example

“Customers can still find their tools tomorrow” illustrates the goal. It leaves open what happens between the two visits.

The [restart rule](../examples/material-lookup/specifications/business/rules/persistent-identity.md) fixes the dataset, identifies the item and requires a restart. The acceptance criterion is that the same ID still returns the same item. The scenario tells us to make a request in each application lifetime and compare both results with the known item.

Use real components wherever the outcome depends on their interaction. A stub programmed to return the wrench twice cannot demonstrate successful initialization.

## Review

Compare related rules. If one says a search returns one row per order line and another says one row per physical item, consider a line containing three items and agree on the expected result. Settle that decision before proposing the implementation.
