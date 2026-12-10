# Contributing to Papilio Graph

The checkout supports Python 3.11 through 3.14. Reuse `.venv` if it already
exists. Otherwise create it with `python -m venv .venv`.

```sh
.venv/bin/python -m pip install --upgrade 'pip>=25.1'
.venv/bin/python -m pip install --group dev -e '.[neo4j,neo4j-dishka,neo4j-spatial]'
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m pyright --pythonpath .venv/bin/python
.venv/bin/python -m pytest
.venv/bin/python -m build
.venv/bin/python -m twine check --strict dist/*
```

The CI workflow installs the built wheel outside the checkout on each
supported Python version. The Neo4j integration tests use a disposable
database specified by `PAPILIO_TEST_NEO4J_URL`. See the
[Neo4j guide](docs/neo4j.md) to start one locally.

## Build and test the optional Rust algorithms

The base and Neo4j wheels do not need a Rust compiler. To work on the optional
algorithms from this checkout, install Rust, then build the native and base
wheels into the same local directory.

~~~sh
.venv/bin/python -m pip install 'maturin>=1.14,<2'
.venv/bin/maturin build --release --locked \
  --manifest-path papilio_graph/algo/_rust/Cargo.toml --out "$PWD/dist"
.venv/bin/python -m build
.venv/bin/python -m pip install --no-index --find-links dist \
  'papilio-graph[algo]'
.venv/bin/python -m pytest tests/integration/algo
~~~

For standalone verification, repeat the install in a clean environment and
run the tests from outside the checkout. The native wheel is a separate
internal distribution from this repository. Ordinary consumers of a published
binary wheel do not need Rust or a system math library.

The wheel matrix targets regular CPython 3.11 and newer on Linux (glibc and
musl), macOS, and Windows, all on x86-64 and ARM64. The workflow tests the
installed wheel on each native platform and retains a source distribution
for users with a Rust toolchain.

## Publishing

The base version must match the release tag. The `algo` extra pins the
version of the Rust companion, which only needs a new release when it changes.
The two PyPI projects, `papilio-graph` and
`papilio-graph-algo`, use the same Trusted Publisher settings: owner
`amupouya`, repository `papilio-graph`, workflow `ci.yml`, and environment
`pypi`.

Verify CI for the base package and Neo4j on `main`, then tag the verified
commit. Publish the base distribution first:

```sh
gh workflow run ci.yml --ref v0.1.1 -f publish=base
```

Once the matching base version is available on PyPI, dispatch the same tag
with `publish=algo` to publish the tested Rust wheel matrix. This run
installs the full `papilio-graph[algo]` extra from PyPI and reruns the
algorithm tests.
