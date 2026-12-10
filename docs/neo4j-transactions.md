# Transaction decorators

Use `@tx.write` or `@tx.read` on the service function that owns the whole
transaction. The startup code still opens the driver. Importing the service
does not open a connection or start a transaction.

Run the [Neo4j quickstart](neo4j.md) first to install the extra, start Neo4j,
and create `guides.py`. Save this example beside it as `edit_guides.py`:

```python
from asyncio import run
from os import environ

from guides import Guide
from papilio_graph.neo4j.aio import connect, tx


@tx.write
async def add_guide(slug: str) -> Guide:
    guide = Guide(slug=slug)
    return await guide.save()


@tx.read
async def find_guide(slug: str) -> Guide | None:
    return await Guide.nodes.get_or_none(slug=slug)


async def main() -> None:
    async with connect(environ["PAPILIO_NEO4J_URL"]):
        await add_guide("transactions")
        guide = await find_guide("transactions")
        assert guide is not None
        print(guide.slug)


if __name__ == "__main__":
    run(main())
```

Run it once against the demo database. It prints `transactions`.

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python edit_guides.py
```

For synchronous services, import `connect` and `tx` from
`papilio_graph.neo4j.sync` and use ordinary `def` and `with`. Use synchronous
models with that API.

Each call opens a fresh Neomodel transaction using the selected access mode.
The context commits on a normal return and rolls back when an exception,
including task cancellation, leaves the function. Papilio does not retry the
function or change which exceptions Neomodel raises.

Put the decorator on the outer service function. Helpers it calls should not
start another transaction. Keep streaming or lazy reads inside that boundary
instead of returning an unevaluated result. Use `db.transaction`,
`db.read_transaction`, or `db.write_transaction` as native context managers
when the transaction belongs to an explicit block or needs native options.
