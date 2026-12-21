# From a meeting to a test

A customer says, “I ordered three identical wrenches. I need to see what happened to each one.”

The goal gives a manager enough information to decide whether the work matters. The next step needs more precision. If the three wrenches share an order line, should the search show one result or three?

Suppose the customer wants a result for each physical item. Give the three wrenches distinct histories, search for the order and select each result. Check the history shown against the history of the selected item. Three rows that all open the same history would fail.

This scenario already describes an integration test. It also raises a design question. How do we recognize the same physical item across services? The [material lookup example](material-lookup/README.md) takes a narrower slice of that problem and follows one stable ID across a restart.
