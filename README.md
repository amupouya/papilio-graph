<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-graph/main/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-graph/main/assets/logo-light.svg" width="540" alt="Papilio Graph">
  </picture>
  <h1>Papilio Graph</h1>
  <p>Typed Neo4j models and native graph and tree algorithms for modular Python applications.</p>
  <p>Powered by <a href="https://neo4j.com/">Neo4j</a>, <a href="https://neomodel.readthedocs.io/">Neomodel</a>, and <a href="https://pyo3.rs/">PyO3</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/CHANGELOG.md"><img alt="Repository version 0.1.1" src="https://img.shields.io/badge/version-0.1.1-007D85"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="Published version on PyPI" src="https://img.shields.io/pypi/v/papilio-graph?color=007D85"></a>
    <a href="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="Python 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/docs/README.md">Documentation</a> ·
    <a href="https://github.com/amupouya/papilio-graph/releases">Releases</a> ·
    <a href="https://github.com/amupouya/papilio-graph/blob/main/CHANGELOG.md">Changelog</a> ·
    <a href="https://github.com/amupouya/papilio-graph/blob/main/README.fa.md">فارسی</a>
  </p>
</div>

Papilio Graph supports two independent paths. Model a persistent graph
with Neo4j, or run algorithms on an in-memory graph without a database.
Neither path depends on an AI runtime or a web framework.

## What you can build

| Capability | What you can do |
| --- | --- |
| [Neo4j models][neo4j] | Define typed nodes and relationships with native sync or async Neomodel APIs. |
| [Queries][queries] and [transactions][transactions] | Traverse relationships, stream projections, and give application services a read or write transaction. |
| [Batch loading][batch] and [schema plans][schema] | Import relationships in bounded batches and compare model constraints against the database. |
| [Dishka][dishka] | Give the application container ownership of a sync or async Neo4j connection. |
| [In-memory graph and tree algorithms][algo] | Find routes, components, cuts, flows, and rooted-tree queries on a native Rust snapshot. |

## Installation

Install the extra you need. The base package has no mandatory dependencies.

```sh
python -m pip install 'papilio-graph[neo4j]'
python -m pip install 'papilio-graph[algo]'
```

For spatial properties or dependency injection, see the
[properties][properties] and [Dishka][dishka] guides.

## Find a weighted path

Run this example with the `algo` extra. It prints `('web', 'api', 'db')`.

```python
from papilio_graph.algo import graph

network = graph.from_edges(
    [("web", "api", 2), ("api", "db", 3), ("web", "db", 8)],
    directed=True,
)
path = network.shortest_path("web", "db")
assert path is not None
print(path.nodes)
```

See the [Neo4j quickstart][neo4j] for a persistent example and the
[benchmarks][benchmarks] for reproducible in-memory comparisons.

## License

Papilio Graph is released under the [MIT license](https://github.com/amupouya/papilio-graph/blob/main/LICENSE).

[neo4j]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j.md
[queries]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-queries.md
[transactions]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-transactions.md
[batch]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-batch.md
[schema]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-schema.md
[properties]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-properties.md
[dishka]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-dishka.md
[algo]: https://github.com/amupouya/papilio-graph/blob/main/docs/algo.md
[benchmarks]: https://github.com/amupouya/papilio-graph/blob/main/benchmarks/README.md
