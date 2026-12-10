# Import edges in batches

Install the Neo4j extra and start the disposable server from the
[Neo4j quickstart](neo4j.md). Save this example as `import_edges.py` and run
it against a fresh demo database. It prints `3 2` for three rows committed
in two batches.

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python import_edges.py
```

```python
from asyncio import run
from os import environ

from papilio_graph.neo4j.aio import Node, Rel, batch, connect, prop, rel


class ImportTopic(Node):
    slug = prop.Str(required=True, unique_index=True)


class About(Rel):
    uid = prop.Str(required=True, unique_index=True)
    weight = prop.Float(required=True)


class ImportGuide(Node):
    slug = prop.Str(required=True, unique_index=True)
    topics = rel.To(ImportTopic, "IMPORT_ABOUT", model=About)


about_import = batch.Edges(
    ImportGuide.topics, source=ImportGuide.slug, target=ImportTopic.slug, key=About.uid
)


async def main() -> None:
    async with connect(environ["PAPILIO_NEO4J_URL"]) as db:
        # Provision once during deployment in a real application.
        await db.install_labels(ImportGuide)
        await db.install_labels(ImportTopic)

        await ImportGuide(slug="install").save()
        await ImportTopic(slug="python").save()
        rows = (
            batch.Edge("install", "python", About(uid=f"link-{i}", weight=i / 10))
            for i in range(3)
        )
        report = await about_import.merge(rows, batch_size=2)
        print(report.written, report.batches)


if __name__ == "__main__":
    run(main())
```

Bind `Edges` once next to the feature's model declarations. Binding performs
no database I/O. The first nonempty batch checks the three single-property
uniqueness constraints using `SHOW CONSTRAINTS`. The import never installs
constraints or creates missing nodes. The async importer accepts ordinary
and async iterables. The sync equivalent is `papilio_graph.neo4j.sync.batch`
with synchronous models and no `await`.

The relationship key identifies the edge, including when a pair of nodes
has multiple edges. Reusing the key with the same endpoints updates that
edge. Reusing it for different endpoints raises the native uniqueness error.
Duplicate keys within one batch are rejected. Only properties declared on
the relationship model are written. A declared property with a `None` value
is removed, following native Cypher property semantics.

A batch uses one native write query and owns its transaction. Do not wrap
the import in `db.transaction` or `@tx.write`. Bulk writes are for outgoing
relationships without cardinality restrictions or exclusion groups. They
do not invoke Neomodel's per-object hooks or relationship checks. Use
`connect()` or `save()` when those checks or hooks are part of the operation.

If an endpoint is missing, `MissingEndpoints` contains the committed
`report` and the rejected `rows`. Each rejected row gives a one-based input
position, edge key, endpoint keys, and which side was missing. The entire
current batch rolls back and later rows are not consumed. Previously
committed batches remain committed. `Report.written` counts committed input
rows, not unique edges or newly created edges.
