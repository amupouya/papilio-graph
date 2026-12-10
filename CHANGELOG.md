# Changelog

## 0.1.1

- Document setup for Neo4j and in-memory graph algorithms in English and Persian.
- Link the guides, examples, release files, and benchmarks from the package page.
- Keep the optional Rust companion pinned to version 0.1.0. No runtime API changed.

## 0.1.0

- Establish the typed package and installed-wheel checks.
- Add sync and async Neomodel integrations for Neo4j with native models,
  typed outgoing relationships, and application-owned connection contexts.
- Document and verify multi-hop paths, projections, and native result
  streaming, including closing the session when iteration stops early.
- Add signature-preserving `tx.read` and `tx.write` decorators for native
  Neo4j transactions in both sync and async services.
- Import keyed edges in bounded batches with one native write query per batch,
  committed progress, and explicit missing-endpoint reports.
- Compare model-declared Neo4j indexes and unique constraints with the live
  schema without changing it.
- Expose the remaining native temporal properties and custom property base.
  Add independently installable spatial properties and Dishka connection providers.
- Add optional Rust-powered in-memory graph and tree algorithms, including
  traversal, routing, connectivity, flow, PageRank, and fixed-length walks.
- Build snapshots directly from Python edges in Rust, without a second edge
  list. Configure and smoke-test wheel builds across Linux, macOS, and Windows.
