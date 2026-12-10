# Paths, projections, and streaming

Run the [Neo4j quickstart](neo4j.md) first to create two guides connected to a
shared topic. Save this example as `query_guides.py` beside `guides.py` and run
it on the same demo server:

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python query_guides.py
```

The first line prints `['install', 'python', 'upgrade']` in traversal order.
The second prints `install`, the first projected slug in a streaming read.

```python
from asyncio import run
from os import environ

from neo4j.graph import Path as NativePath

from guides import Guide, Topic
from papilio_graph.neo4j.aio import Path, connect

RELATED = """
MATCH p = (:Guide {slug: $slug})-[:ABOUT]->(:Topic)<-[edge:ABOUT]-(related:Guide)
WHERE related.slug <> $slug AND edge.weight >= $min_weight
RETURN p AS path, related.slug AS slug
ORDER BY slug
LIMIT 1
"""


async def main() -> None:
    async with connect(environ["PAPILIO_NEO4J_URL"]) as db:
        driver = db.driver
        assert driver is not None

        result = await driver.execute_query(
            RELATED, database_="neo4j", slug="install", min_weight=0.8
        )
        (row,) = result.records
        native_path: object = row["path"]
        assert isinstance(native_path, NativePath)
        path = Path(native_path)
        print([node.slug for node in path.nodes if isinstance(node, (Guide, Topic))])

        async with driver.session(database="neo4j", fetch_size=100) as session:
            rows = await session.run(
                "MATCH (g:Guide) RETURN g.slug AS slug ORDER BY slug"
            )
            async for row in rows:
                print(row["slug"])
                break


if __name__ == "__main__":
    run(main())
```

Use the native driver path unchanged when the application wants the raw
graph objects. The exported `Path` resolves registered node and relationship
models from that object. For small results mixing paths and custom columns,
`db.cypher_query(..., resolve_objects=True)` can also resolve models directly.
Both `execute_query()` and `cypher_query()` materialize their results.

For large reads or consumers that may stop early, keep `session.run()` and
result iteration inside the same session context. Set `database` explicitly
when opening a native session because Neomodel's target database setting does
not configure arbitrary driver sessions. The sync path uses `with` and `for`
in `papilio_graph.neo4j.sync`. For model results in async code, you can also
iterate `async for guide in Guide.nodes` without collecting them with `all()`.

`fetch_size` controls the driver's batch size, not the total number of rows.
Use `LIMIT` when the query should return at most a fixed number of matches.
Server-side sorting and aggregation can still require memory even if the
client consumes rows incrementally.
