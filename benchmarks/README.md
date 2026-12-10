# In-memory graph benchmark

The [runner](algo.py) creates a deterministic directed weighted graph with
no parallel edges in this workload. Each backend receives the same edge list.
It reports the median of five independent builds and five operations on
the last graph. BFS returns all visited keys, without requiring the same
tie order. The weighted query returns a fully materialized dictionary of
distances from one source, including the source itself. Distance checksums
match across backends.

Linux x86-64, AMD Ryzen 7 3750H, CPython 3.13.7. Times are milliseconds.
Peak RSS is whole-process peak, including imports and input construction,
reported in MiB.

| Nodes / edges | Backend | Build | BFS | Distances | Peak RSS |
| --- | --- | ---: | ---: | ---: | ---: |
| 20k / 120k | Papilio before native ingestion | 49.55 | 1.43 | 5.76 | 49.69 |
| 20k / 120k | Papilio | 15.65 | 2.01 | 7.42 | 47.52 |
| 20k / 120k | NetworkX 3.7 | 196.82 | 16.96 | 59.56 | 93.69 |
| 20k / 120k | rustworkx 0.18.1 | 15.26 | 13.23 | 12.39 | 48.86 |
| 20k / 120k | igraph 1.0.0 | 41.60 | 1.54 | 10.10 | 65.72 |
| 100k / 400k | Papilio before native ingestion | 204.32 | 10.56 | 39.23 | 134.88 |
| 100k / 400k | Papilio | 57.23 | 8.94 | 35.15 | 132.93 |
| 100k / 400k | NetworkX 3.7 | 661.77 | 75.90 | 223.77 | 258.94 |
| 100k / 400k | rustworkx 0.18.1 | 51.10 | 47.14 | 59.95 | 124.30 |
| 100k / 400k | igraph 1.0.0 | 119.57 | 10.89 | 51.78 | 141.87 |

The old constructor built a second, normalized edge list in Python before
Rust built the CSR adjacency. The new constructor consumes the original
edges from Rust. For predeclared dense integer labels (`nodes=range(n)`),
it uses the existing integer indices without a hash lookup for each endpoint.
Other hashable labels still use Python's key semantics.

On the larger fixture, median construction dropped by 3.57× and rustworkx
was still slightly faster. With string labels on the same larger fixture,
Papilio went from 199.71 ms to 78.40 ms and NetworkX took 650.76 ms. The
string-label fixture does not compare the indexed rustworkx API.

Papilio and rustworkx both keep their own graph
representations. rustworkx's weighted API executes a Python edge-weight
callback, and its BFS interface requires flattening successor groups for the
same output. These are public caller paths, not isolated kernel comparisons.
The benchmark does not cover custom hash methods, real-world skews, flow,
PageRank, fixed-length walks, or tree queries.

Reproduce each result in a separate process with both Papilio wheels and the
reference packages installed.

~~~sh
python benchmarks/algo.py papilio --nodes 100000 --width 4
python benchmarks/algo.py networkx --nodes 100000 --width 4
python benchmarks/algo.py rustworkx --nodes 100000 --width 4
python benchmarks/algo.py igraph --nodes 100000 --width 4
python benchmarks/algo.py papilio --nodes 100000 --width 4 --string-labels
~~~

[Raw repeated measurements](construction-linux-x86_64.jsonl)
and [original single-build measurements](results-linux-x86_64.jsonl).
