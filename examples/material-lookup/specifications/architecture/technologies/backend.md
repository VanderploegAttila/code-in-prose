# Backend technologies

One Python 3.13 service exposes a read-only FastAPI endpoint backed by in-memory SQLite.

The in-memory database disappears when the application shuts down. The [startup procedure](../structure/backend.md#application-lifetime) restores the packaged data so that existing lookup URLs keep working.
