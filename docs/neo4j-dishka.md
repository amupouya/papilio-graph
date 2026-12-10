# Optional Dishka connection providers

Install from this checkout and start the disposable Neo4j server from the
[Neo4j quickstart](neo4j.md).

```sh
python -m pip install '.[neo4j-dishka]'
```

Save as `with_dishka.py` and run it against that server. It prints `1`.

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python with_dishka.py
```

```python
from asyncio import run
from os import environ

from dishka import make_async_container

from papilio_graph.neo4j.dishka import AsyncConnectionProvider, AsyncDatabase


async def main() -> None:
    provider = AsyncConnectionProvider(environ["PAPILIO_NEO4J_URL"])
    container = make_async_container(provider)
    try:
        # Resolve the APP dependency at startup, before serving requests.
        await container.get(AsyncDatabase)

        async with container() as request:
            db = await request.get(AsyncDatabase)
            driver = db.driver
            assert driver is not None
            result = await driver.execute_query("RETURN 1 AS number")
            print(result.records[0]["number"])
    finally:
        await container.close()


if __name__ == "__main__":
    run(main())
```

Use `ConnectionProvider` and `Database` from the same module with
`make_container()` for a synchronous application. Resolve `container.get(Database)`
at startup, and call `container.close()` at shutdown.

Dishka resolves APP dependencies lazily, so configuring the provider alone
does not open a connection. A child scope receives the same database. The
provider uses the startup connection context and does not create schema, scan
for models, or open a transaction. Native Neomodel uses one process-wide
driver per mode. Do not start a second provider for the same mode while the
first connection is open.
