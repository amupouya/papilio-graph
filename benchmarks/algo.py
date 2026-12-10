"""Compare equivalent builds, BFS visit sets, and shortest-distance results."""

import argparse
import gc
import json
import platform
import resource
from collections.abc import Callable
from importlib.metadata import version
from math import isfinite
from statistics import median
from time import perf_counter


def measure(operation: Callable[[], object], repeats: int) -> tuple[float, object]:
    durations: list[float] = []
    result = None
    for _ in range(repeats):
        start = perf_counter()
        result = operation()
        durations.append(perf_counter() - start)
    return median(durations), result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "backend", choices=("papilio", "networkx", "rustworkx", "igraph")
    )
    parser.add_argument("--nodes", type=int, default=20_000)
    parser.add_argument("--width", type=int, default=6)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--build-repeats", type=int, default=5)
    parser.add_argument("--string-labels", action="store_true")
    options = parser.parse_args()
    size = options.nodes
    if not 1 <= options.width < size or min(options.repeats, options.build_repeats) < 1:
        parser.error("Use positive repetitions and 1 <= width < nodes.")
    if options.string_labels and options.backend not in ("papilio", "networkx"):
        parser.error("Use string labels with papilio or networkx.")

    nodes = [f"node-{i}" for i in range(size)] if options.string_labels else range(size)
    source_key = nodes[0]
    edges = [
        (
            nodes[source],
            nodes[(source + shift) % size],
            float(1 + ((source ^ shift) % 13)),
        )
        for source in range(size)
        for shift in range(1, options.width + 1)
    ]
    backend = options.backend
    if backend == "papilio":
        from papilio_graph.algo import graph

        def build():
            return graph.from_edges(edges, directed=True, nodes=nodes)

        def bfs(net):
            return net.bfs(source_key)

        def distances(net):
            return net.distances(source_key)

        dependency = "papilio-graph"
    elif backend == "networkx":
        import networkx as nx

        def build():
            net = nx.DiGraph()
            net.add_nodes_from(nodes)
            net.add_weighted_edges_from(edges)
            return net

        def bfs(net):
            return (
                source_key,
                *(target for _, target in nx.bfs_edges(net, source_key)),
            )

        def distances(net):
            return nx.single_source_dijkstra_path_length(net, source_key)

        dependency = "networkx"
    elif backend == "rustworkx":
        import rustworkx as rx

        def build():
            net = rx.PyDiGraph(multigraph=True)
            net.add_nodes_from(range(size))
            net.add_edges_from(edges)
            return net

        def bfs(net):
            return (
                0,
                *(
                    node
                    for _, children in rx.bfs_successors(net, 0)
                    for node in children
                ),
            )

        def distances(net):
            result = dict(rx.digraph_dijkstra_shortest_path_lengths(net, 0, float))
            result[0] = 0.0
            return result

        dependency = "rustworkx"
    else:
        import igraph

        def build():
            net = igraph.Graph(
                n=size, edges=[(a, b) for a, b, _ in edges], directed=True
            )
            net.es["weight"] = [weight for _, _, weight in edges]
            return net

        def bfs(net):
            return tuple(net.bfs(0, mode="out")[0])

        def distances(net):
            row = net.distances(source=0, weights="weight", mode="out")[0]
            return {node: cost for node, cost in enumerate(row) if isfinite(cost)}

        dependency = "igraph"

    gc.collect()
    build_times: list[float] = []
    net = None
    for _ in range(options.build_repeats):
        net = None
        start = perf_counter()
        net = build()
        build_times.append(perf_counter() - start)
    bfs_seconds, visits = measure(lambda: bfs(net), options.repeats)
    route_seconds, costs = measure(lambda: distances(net), options.repeats)

    assert len(set(visits)) == len(costs) == size
    assert costs[source_key] == 0
    print(
        json.dumps(
            {
                "backend": backend,
                "version": version(dependency),
                "python": platform.python_version(),
                "nodes": size,
                "edges": len(edges),
                "labels": "string" if options.string_labels else "dense_integer",
                "build_median_seconds": median(build_times),
                "build_samples_seconds": build_times,
                "bfs_median_seconds": bfs_seconds,
                "distances_median_seconds": route_seconds,
                "distance_sum": sum(costs.values()),
                "process_peak_rss_bytes": resource.getrusage(
                    resource.RUSAGE_SELF
                ).ru_maxrss
                * (1 if platform.system() == "Darwin" else 1024),
            }
        )
    )


if __name__ == "__main__":
    main()
