# Keep a demo material identifiable across restarts

A customer [investigating an item](../goals/investigate-material.md) must be able to retrieve the same item by its ID after a successful restart with the same demo data.

## Acceptance scenario

Start the application with the packaged data containing the [wrench shown in the client contract](../../code/contracts/client.md). Request it by its UUID, restart the application and repeat the same request. Both responses must return HTTP 200 with exactly that wrench’s ID and name in a one-item array.

## Related operation

The [material service](../../code/contracts/material-service.md) delegates the lookup. The [application lifetime](../../architecture/structure/backend.md#application-lifetime) determines whether the same data is available after restart.
