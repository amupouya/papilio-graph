<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" width="540" alt="Papilio Graph">
  </picture>
  <h1>Papilio Graph</h1>
  <p>Typed graph database tools for modular Python applications.</p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml/badge.svg"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="PyPI version" src="https://img.shields.io/pypi/v/papilio-graph?logo=pypi&amp;logoColor=white"></a>
    <a href="CONTRIBUTING.md"><img alt="Python 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-007D85"></a>
  </p>
  <p><a href="docs/README.md">Documentation</a> · <a href="CONTRIBUTING.md">Contributing</a> · <a href="README.fa.md">فارسی</a></p>
</div>

Papilio Graph is a standalone Python library for graph databases and
in-memory graph algorithms. It does not depend on an AI runtime or a web
framework.

The first integration uses native Neomodel graph models on Neo4j. Follow the
[Neo4j quickstart](docs/neo4j.md) to define nodes and relationships and run
a filtered traversal. For graph analysis without a database, use the optional
[Rust algorithms](docs/algo.md) for in-memory graphs and rooted trees.

## Install

Choose the integration you need:

```sh
python -m pip install 'papilio-graph[neo4j]'
python -m pip install 'papilio-graph[algo]'
```

## License

[MIT](LICENSE)
