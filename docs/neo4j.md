# Neo4j

Install the Neo4j extra from this checkout:

```sh
python -m pip install '.[neo4j]'
```

Start a disposable Neo4j server for the example. This publishes Bolt on the
loopback interface only. Wait for Neo4j to report it has started.

```sh
docker run --rm -p 127.0.0.1:7687:7687 \
  -e NEO4J_AUTH=neo4j/demo-only-password neo4j:5.26-community
```

In another terminal, save the next block as `guides.py`. Run it against a fresh
demo server. It prints `['python']`.

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python guides.py
```

```python
from asyncio import run
from os import environ

from papilio_graph.neo4j.aio import Node, Rel, connect, prop, rel


class Topic(Node):
    slug = prop.Str(required=True, unique_index=True)


class About(Rel):
    weight = prop.Float(required=True)


class Guide(Node):
    slug = prop.Str(required=True, unique_index=True)
    topics = rel.To(Topic, "ABOUT", model=About)


async def main() -> None:
    async with connect(environ["PAPILIO_NEO4J_URL"]) as db:
        # Provision a fresh demo database. A real app does this in deployment.
        await db.install_labels(Topic)
        await db.install_labels(Guide)

        async with db.transaction:
            guide = await Guide(slug="install").save()
            peer = await Guide(slug="upgrade").save()
            topic = await Topic(slug="python").save()
            await guide.topics.connect(topic, {"weight": 0.9})
            await peer.topics.connect(topic, {"weight": 0.8})

        topics = await guide.topics.match(weight__gte=0.8).all()
        print([topic.slug for topic in topics])


if __name__ == "__main__":
    run(main())
```

In a modular application, declare `Topic` in its own feature and import the
class where the relationship is declared. Open `connect()` once at startup
and close it after outstanding requests finish. It owns the native Neomodel
connection. Neomodel shares this driver process-wide for the selected sync or
async mode. A nested `connect()` raises instead of replacing that driver.
Use the native `Config` and `set_config()` exports before startup for options
such as pool sizing, timeouts, and the default database.

The synchronous API lives in `papilio_graph.neo4j.sync`. Use `with connect(...)`
and `with db.transaction` for sync code. Both transaction modes are native
Neomodel transactions. Exiting after an error rolls back pending writes. The
context does not provision schema or retry the application block.

For a service function that owns its transaction, use the
[typed transaction decorators](neo4j-transactions.md). They preserve the
function's arguments and return type while using the same native transactions.

`guide.topics.match(...)` filters properties of the relationship.
`guide.topics.filter(...)` filters properties of its target. `rel.To()`
provides target and result hints while using the original relationship
manager. With Neomodel 7.0.0, Pyright can infer the expected target without
rejecting every wrong node type. Neomodel still rejects a node of the wrong
class at runtime. Use `rel.RelationshipTo`
or `rel.RelationshipFrom` for native forward references by name.

`connect()` on a relationship is native Neomodel behavior, not an update by
edge ID. To change the weight of an existing relationship, read the edge,
assign its new weight, and call `save()` on the edge. For multiple parallel
edges, select the exact edge rather than taking the first one returned.
Continue with [paths, projections, and streaming](neo4j-queries.md) for a
multi-hop query on these same guides and a streaming read of projections.
