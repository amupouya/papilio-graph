# Review the schema before deployment

Install the Neo4j extra and start the disposable server from the
[Neo4j quickstart](neo4j.md). Save this example as `review_schema.py` and run
it on a fresh demo database. It prints `missing`, then `unchanged` after the
explicit call to Neomodel's installer.

```sh
PAPILIO_NEO4J_URL=bolt://neo4j:demo-only-password@127.0.0.1:7687 python review_schema.py
```

```python
from asyncio import run
from os import environ

from papilio_graph.neo4j.aio import Node, connect, prop, schema


class SchemaExampleGuide(Node):
    slug = prop.Str(required=True, unique_index=True)


async def main() -> None:
    async with connect(environ["PAPILIO_NEO4J_URL"]) as db:
        (before,) = await schema.plan(SchemaExampleGuide)
        print(before.status)

        # Explicit demo deployment, separate from the read-only plan.
        if before.status == "missing":
            await db.install_labels(SchemaExampleGuide)

        (after,) = await schema.plan(SchemaExampleGuide)
        print(after.status)


if __name__ == "__main__":
    run(main())
```

In a modular application, pass the node classes chosen for deployment, for
example `await schema.plan(Guide, Topic)`. The plan reads indexed fields on
those nodes and their declared relationship models. It does not import feature
modules or scan globally for models. The sync entrypoint is
`papilio_graph.neo4j.sync.schema.plan` with synchronous node classes.

| Status | Meaning |
| --- | --- |
| `missing` | Nothing matching this declaration exists. The plan does not create it. |
| `unchanged` | An equivalent definition exists, even if it has a custom name. |
| `conflict` | The relevant index has different settings or has failed, or an existing object would block the declaration. |

Each change includes its declared `rule`, the `existing_name` and index
`state` if present, and any `differences`. `unchanged` describes equivalence,
not readiness. For example, an equivalent index can still be `POPULATING`.

The plan covers the single-property range, uniqueness, full-text, and vector
declarations that `db.install_labels()` reads from native models. It checks
the declared analyzer, consistency, vector dimensions, and similarity. Extra
options the model doesn't declare, such as Neo4j's vector index tuning, do not
count as drift. Native catalogs require access to `SHOW INDEXES` and
`SHOW CONSTRAINTS`. The plan does not audit unrelated database objects or
validate existing data, and it does not install, drop, or rebuild anything.
