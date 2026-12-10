from collections.abc import Iterator
from importlib.util import find_spec
from typing import assert_type

import pytest

if find_spec("_papilio_graph_algo") is None:
    pytest.skip(
        "Install the native algo wheel for this suite.", allow_module_level=True
    )
else:
    from papilio_graph.algo import graph


def test_route_preserves_parallel_edge_identity_and_zero_weight() -> None:
    def edges() -> Iterator[tuple[str, str, float]]:
        yield "api", "cache", 5
        yield "api", "cache", 0
        yield "cache", "db", 2
        yield "api", "db", 4

    network = graph.from_edges(edges(), directed=True, nodes=["isolated"])

    assert_type(network, graph.Graph[str])
    assert network.nodes == ("isolated", "api", "cache", "db")
    assert network.neighbors("api") == ("cache", "cache", "db")
    assert network.edge_count == 4
    route = network.shortest_path("api", "db")
    assert_type(route, graph.Path[str] | None)
    assert route == graph.Path(("api", "cache", "db"), (1, 2), 2)
    assert network.edge(1) == graph.Edge(1, "api", "cache", 0.0)
    assert network.distances("api") == {"api": 0.0, "cache": 0.0, "db": 2.0}
    assert network.shortest_path("api", "isolated") is None
    assert dict(network.all_pairs_distances())["db"] == {"db": 0.0}
    assert network.shortest_path("db", "db") == graph.Path(("db",), (), 0.0)
    assert network.shortest_path("api", "db", method="bfs") == graph.Path(
        ("api", "db"), (3,), 1.0
    )


def test_dense_keys_allow_additional_labels_and_keep_python_key_identity() -> None:
    edges: list[tuple[int | str, int | str]] = [
        (True, "external"),
        ("external", -1),
        (-1, 2**80),
        (0, 1),
    ]
    network = graph.from_edges(iter(edges), directed=True, nodes=range(3))

    assert network.nodes == (0, 1, 2, "external", -1, 2**80)
    assert network.edge(0) == graph.Edge(0, 1, "external", 1.0)
    assert type(network.edge(0).source) is int
    assert network.bfs(0) == (0, 1, "external", -1, 2**80)


def test_non_dense_range_does_not_change_label_order() -> None:
    network = graph.from_edges([(0, 4), (2, 0)], nodes=range(2, 6, 2))
    assert network.nodes == (2, 4, 0)
    assert network.edge(0) == graph.Edge(0, 0, 4, 1.0)


def test_traversals_and_connectivity_keep_direction() -> None:
    network = graph.from_edges(
        [(0, 1), (0, 2), (1, 3), (3, 0), (3, 4)], directed=True, nodes=[5]
    )
    assert network.bfs(0) == (0, 1, 2, 3, 4)
    assert network.dfs(0) == (0, 1, 3, 4, 2)
    assert network.components() == ((5,), (0, 1, 2, 3, 4))
    assert {frozenset(group) for group in network.components(strong=True)} == {
        frozenset([0, 1, 3]),
        frozenset([2]),
        frozenset([4]),
        frozenset([5]),
    }
    with pytest.raises(ValueError, match="cycle"):
        network.topological_sort()

    dependencies = graph.from_edges([("web", "app"), ("db", "app")], directed=True)
    assert dependencies.topological_sort() == ("web", "db", "app")


def test_negative_weights_and_cycles_are_explicit() -> None:
    network = graph.from_edges([(0, 1, 5), (0, 2, 1), (1, 2, -8)], directed=True)
    assert network.shortest_path(0, 2) == graph.Path((0, 1, 2), (0, 2), -3)
    with pytest.raises(ValueError, match="nonnegative"):
        network.shortest_path(0, 2, method="dijkstra")

    cycle = graph.from_edges(
        [(0, 1, 1), (2, 3, -2), (3, 2, 1)], directed=True, nodes=[4]
    )
    assert cycle.distances(0) == {0: 0.0, 1: 1.0}
    with pytest.raises(ValueError, match="negative-weight cycle"):
        cycle.distances(2)
    with pytest.raises(KeyError):
        cycle.bfs(99)
    with pytest.raises(ValueError, match="finite"):
        graph.from_edges([(0, 1, float("nan"))])


def test_spanning_forest_handles_disconnected_graphs_and_parallel_edges() -> None:
    network = graph.from_edges(
        [(0, 1, 7), (0, 1, 2), (0, 0, -9), (1, 2, 3), (3, 4, 1)],
        nodes=[5],
    )
    assert tuple(edge.id for edge in network.minimum_spanning_forest()) == (4, 1, 3)
    assert network.shortest_path(4, 3, method="bfs") == graph.Path((4, 3), (4,), 1)
    with pytest.raises(IndexError):
        network.edge(-1)


def test_cuts_use_edge_ids_in_multigraphs() -> None:
    network = graph.from_edges(
        [(0, 1), (0, 1), (1, 2), (2, 3), (3, 1), (3, 4), (4, 4)],
        nodes=[5],
    )
    assert network.cuts() == graph.Cuts((5,), (1, 3))


def test_max_flow_tracks_parallel_edges_and_cut_side() -> None:
    edges: list[tuple[str, str, float]] = [
        ("s", "a", 3),
        ("s", "a", 2),
        ("s", "b", 2),
        ("a", "b", 2),
        ("a", "t", 3),
        ("b", "t", 4),
        ("b", "a", 1),
    ]
    network = graph.from_edges(edges, directed=True)
    flow = network.max_flow("s", "t")
    assert_type(flow, graph.Flow[str])
    assert flow.value == 7
    assert flow.source_side == ("s",)
    assert flow.edge_flows == (3, 2, 2, 2, 3, 4, 0)
    with pytest.raises(ValueError, match="distinct"):
        network.max_flow("s", "s")


def test_matching_finds_an_augmenting_path_and_validates_partition() -> None:
    network = graph.from_edges([("a", "1"), ("a", "2"), ("b", "1"), ("b", "1")])
    assert set(network.bipartite_matching(["a", "b"])) == {("a", "2"), ("b", "1")}
    with pytest.raises(ValueError, match="bipartition"):
        network.bipartite_matching(["a"])


def test_pagerank_uses_weights_and_retains_dangling_nodes() -> None:
    network = graph.from_edges(
        [("a", "b", 4), ("a", "c", 1), ("b", "a", 2)],
        directed=True,
        nodes=["isolated"],
    )
    ranks = network.pagerank()
    assert sum(ranks.values()) == pytest.approx(1.0)
    assert ranks["a"] > ranks["b"] > ranks["c"] > ranks["isolated"] > 0
    assert network.pagerank(damping=0) == dict.fromkeys(network.nodes, 0.25)
    with pytest.raises(ValueError, match="converge"):
        network.pagerank(tolerance=1e-14, max_iter=1)


def test_fixed_length_walks_share_sparse_and_matrix_contracts() -> None:
    network = graph.from_edges(
        [(0, 1, 3), (0, 1, 1), (1, 0, -2), (0, 0, 2)], directed=True
    )
    for method in ("sparse", "matrix"):
        assert network.walk_count(0, 0, 2, method=method) == 3
        assert network.walk_count(0, 1, 0, method=method) == 0
        assert network.shortest_walk(0, 0, 2, method=method) == -1
        assert network.shortest_walk(0, 1, 0, method=method) is None

    loops = graph.from_edges([(0, 0), (0, 0)], directed=True)
    assert loops.walk_count(0, 0, 10**9, modulus=1009) == pow(2, 10**9, 1009)
    with pytest.raises(OverflowError, match="128 bits"):
        loops.walk_count(0, 0, 128)


def test_eulerian_walk_uses_parallel_edges_once_and_rejects_bad_starts() -> None:
    network = graph.from_edges([(0, 0), (0, 1), (0, 1), (1, 2)])
    assert network.eulerian_walk(0) is None
    walk = network.eulerian_walk(1)
    assert walk == graph.Path((1, 0, 0, 1, 2), (1, 0, 2, 3), 4.0)

    directed = graph.from_edges([(0, 1), (1, 0), (0, 2), (2, 2)], directed=True)
    assert directed.eulerian_walk(1) is None
    assert directed.eulerian_walk(0) == graph.Path((0, 1, 0, 2, 2), (0, 1, 2, 3), 4.0)

    disconnected = graph.from_edges([(0, 1), (0, 1), (2, 3), (2, 3)])
    assert disconnected.eulerian_walk(0) is None
