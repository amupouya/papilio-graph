# In-memory graph and tree algorithms

The optional Rust engine works on a snapshot built from your own node keys.
It does not use a graph database or replace your Neo4j models. Follow the
[local wheel instructions](../CONTRIBUTING.md#build-and-test-the-optional-rust-algorithms)
to install the current checkout. When published, install it with
`python -m pip install 'papilio-graph[algo]'`. CI targets
regular CPython 3.11 and newer on Linux (including Alpine), macOS, and
Windows on x86-64 and ARM64. Binary wheels need no Rust compiler.

## Graph

~~~python
from papilio_graph.algo import graph

net = graph.from_edges(
    [("web", "api", 2), ("api", "db", 3), ("web", "db", 8)],
    directed=True,
)
path = net.shortest_path("web", "db")
assert path == graph.Path(("web", "api", "db"), (0, 1), 5.0)
~~~

Pairs have weight one. Triples carry a finite floating-point weight.
Pass additional keys with nodes= to keep isolated vertices. Parallel edges
retain their input IDs, starting at zero. Neighbors include one entry per
outgoing edge. Missing keys raise KeyError.

- Use bfs and dfs for ordered traversal from a starting node. Use components
  for weak connectivity and components(strong=True) for directed strongly
  connected components. Topological ordering requires a directed acyclic graph.
- shortest_path returns a path with exact edge IDs or None for an unreachable
  target. distances returns only reachable nodes. Automatic selection uses
  hop count when all edges have weight one, Dijkstra for other nonnegative
  weights, and Bellman–Ford when a negative weight exists. Explicit BFS ignores
  weights. Bellman–Ford rejects negative cycles reachable from the source.
  all_pairs_distances streams the reachable distances one source at a time.
- On an undirected graph, cuts returns both bridge IDs and articulation
  points. minimum_spanning_forest finds one forest across all components;
  isolated vertices remain in the graph even though they have no forest edges.
- max_flow interprets nonnegative weights as capacities in a directed graph
  and returns the total flow, the cut's source side and per-edge flows.
  bipartite_matching finds a maximum cardinality matching in an undirected
  graph using the supplied left partition and ignores edge weights.
- eulerian_walk uses each input edge exactly once from the requested start
  and returns None if there is no such walk. It keeps stable IDs for parallel
  edges and counts each self-loop once.
- pagerank uses nonnegative weights and distributes dangling mass uniformly.
  It raises ValueError if the chosen iteration limit is exhausted.

## Fixed-length walks

Use walk_count for the number of walks with exactly the requested number of
edges, or shortest_walk to minimize the total cost with that same constraint.
A walk may repeat vertices and edges. Parallel edges count separately.
Use modulus for large counts. Without a modulus a count that cannot fit in
128 bits raises OverflowError. Negative weights are supported by shortest_walk,
because the number of edges is fixed.

~~~python
assert net.walk_count("web", "db", 2) == 1
assert net.shortest_walk("web", "db", 2, method="matrix") == 5.0
~~~

The sparse method advances the source vector by one adjacency step at a time.
The matrix method raises the adjacency matrix using binary exponentiation.
It uses ordinary arithmetic for counts and min-plus arithmetic for costs.
Dense matrix storage is quadratic in the vertex count. Automatic dispatch
keeps dense memory bounded and chooses the sparse method where it is cheaper.
The optional Rust wheel has no OpenBLAS or GraphBLAS dependency.

## Tree

~~~python
from papilio_graph.algo import tree

docs = tree.from_edges(
    [("docs", "api"), ("api", "auth"), ("api", "errors")],
    root="docs",
)
assert docs.lca("auth", "errors") == "api"
assert docs.distance("auth", "errors") == 2
assert docs.subtree("api") == ("api", "auth", "errors")
~~~

Use parent, children, ancestors, depth, height, leaves, preorder, subtree,
is_ancestor, lca, distance, path, postorder, diameter and isomorphism on the
same prepared tree. Isomorphism ignores labels and sibling order. Subtrees include
their root. Ancestry includes the node itself; ancestors returns strict
ancestors closest first. The tree validates a single parent per non-root node,
reachability from the root, and the absence of cycles. None is reserved for
the root's missing parent.
