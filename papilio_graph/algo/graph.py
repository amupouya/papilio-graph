"""Typed in-memory algorithms for directed and undirected graphs."""

from collections.abc import Hashable, Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, Literal, TypeAlias, TypeVar

from ._native import CoreGraph

_K = TypeVar("_K", bound=Hashable)
_N = TypeVar("_N", bound=Hashable, covariant=True)

Method: TypeAlias = Literal["auto", "bfs", "dijkstra", "bellman_ford"]
WalkMethod: TypeAlias = Literal["auto", "sparse", "matrix"]

__all__ = [
    "Cuts",
    "Edge",
    "Flow",
    "Graph",
    "Method",
    "Path",
    "WalkMethod",
    "from_edges",
]


@dataclass(frozen=True, slots=True)
class Edge(Generic[_N]):
    """An edge with its stable input position and original endpoint keys."""

    id: int
    source: _N
    target: _N
    weight: float


@dataclass(frozen=True, slots=True)
class Path(Generic[_N]):
    """The node keys, edge IDs and total cost along a route."""

    nodes: tuple[_N, ...]
    edges: tuple[int, ...]
    cost: float


@dataclass(frozen=True, slots=True)
class Cuts(Generic[_N]):
    """Undirected bridges and articulation points."""

    bridges: tuple[int, ...]
    articulation_points: tuple[_N, ...]


@dataclass(frozen=True, slots=True)
class Flow(Generic[_N]):
    """Maximum flow, the minimum cut source side, and flow by input edge ID."""

    value: float
    source_side: tuple[_N, ...]
    edge_flows: tuple[float, ...]


class Graph(Generic[_K]):
    """An immutable snapshot of nodes and edges with reusable native storage."""

    __slots__ = ("_core", "_directed", "_ids", "_nodes")

    def __init__(self, ids: dict[_K, int], core: CoreGraph, *, directed: bool) -> None:
        self._ids = ids
        self._nodes = tuple(ids)
        self._core = core
        self._directed = directed

    @property
    def nodes(self) -> tuple[_K, ...]:
        """Node keys in insertion order, including isolated nodes."""
        return self._nodes

    @property
    def directed(self) -> bool:
        return self._directed

    @property
    def edge_count(self) -> int:
        return self._core.edge_count()

    def __len__(self) -> int:
        return len(self._nodes)

    def __contains__(self, node: object) -> bool:
        return node in self._ids

    def edge(self, id: int) -> Edge[_K]:
        source, target, weight = self._core.edge(id)
        return Edge(id, self._nodes[source], self._nodes[target], weight)

    def neighbors(self, node: _K) -> tuple[_K, ...]:
        """Return one neighbor per outgoing edge, including parallel edges."""
        indices = self._core.neighbors(self._ids[node])
        return tuple(map(self._nodes.__getitem__, indices))

    def bfs(self, start: _K) -> tuple[_K, ...]:
        indices = self._core.bfs(self._ids[start])
        return tuple(map(self._nodes.__getitem__, indices))

    def dfs(self, start: _K) -> tuple[_K, ...]:
        indices = self._core.dfs(self._ids[start])
        return tuple(map(self._nodes.__getitem__, indices))

    def components(self, *, strong: bool = False) -> tuple[tuple[_K, ...], ...]:
        """Return weak components by default or strong directed components."""
        groups = self._core.components(strong)
        get = self._nodes.__getitem__
        return tuple(tuple(map(get, group)) for group in groups)

    def topological_sort(self) -> tuple[_K, ...]:
        """Return an order for a directed acyclic graph."""
        order = self._core.topological()
        return tuple(map(self._nodes.__getitem__, order))

    def minimum_spanning_forest(self) -> tuple[Edge[_K], ...]:
        """Return the chosen edges of an undirected minimum spanning forest."""
        edges = self._core.minimum_spanning_forest()
        return tuple(map(self.edge, edges))

    def cuts(self) -> Cuts[_K]:
        """Return bridge IDs and articulation points in one undirected scan."""
        bridges, points = self._core.cuts()
        keys = tuple(map(self._nodes.__getitem__, points))
        return Cuts(tuple(bridges), keys)

    def pagerank(
        self, *, damping: float = 0.85, tolerance: float = 1e-8, max_iter: int = 100
    ) -> dict[_K, float]:
        """Return weighted PageRank including sinks and isolated nodes."""
        ranks = self._core.pagerank(damping, tolerance, max_iter)
        return dict(zip(self._nodes, ranks, strict=True))

    def max_flow(self, source: _K, sink: _K) -> Flow[_K]:
        """Use edge weights as directed capacities, including parallel edges."""
        value, reachable, flows = self._core.max_flow(
            self._ids[source], self._ids[sink]
        )
        keys = tuple(map(self._nodes.__getitem__, reachable))
        return Flow(value, keys, tuple(flows))

    def bipartite_matching(self, left: Iterable[_K]) -> tuple[tuple[_K, _K], ...]:
        """Return the maximum cardinality matching across the supplied partition."""
        indices = [self._ids[key] for key in left]
        pairs = self._core.bipartite_matching(indices)
        return tuple((self._nodes[a], self._nodes[b]) for a, b in pairs)

    def walk_count(
        self,
        source: _K,
        target: _K,
        steps: int,
        *,
        modulus: int | None = None,
        method: WalkMethod = "auto",
    ) -> int:
        """Count walks of exactly steps edges, with optional modular arithmetic."""
        return self._core.walk_count(
            self._ids[source], self._ids[target], steps, modulus, method
        )

    def shortest_walk(
        self, source: _K, target: _K, steps: int, *, method: WalkMethod = "auto"
    ) -> float | None:
        """Return minimum cost using exactly steps edges, or None if unreachable."""
        return self._core.shortest_walk(
            self._ids[source], self._ids[target], steps, method
        )

    def _path(
        self, result: tuple[list[int], list[int], float] | None
    ) -> Path[_K] | None:
        if result is None:
            return None
        nodes, edges, cost = result
        keys = tuple(map(self._nodes.__getitem__, nodes))
        return Path(keys, tuple(edges), cost)

    def eulerian_walk(self, start: _K) -> Path[_K] | None:
        """Use each input edge once, or return None for an invalid start or graph."""
        result = self._core.eulerian_walk(self._ids[start])
        return self._path(result)

    def shortest_path(
        self, source: _K, target: _K, *, method: Method = "auto"
    ) -> Path[_K] | None:
        """Return the cheapest route, or None when the target is unreachable."""
        result = self._core.route(self._ids[source], self._ids[target], method)
        return self._path(result)

    def distances(self, source: _K, *, method: Method = "auto") -> dict[_K, float]:
        """Return distances to the source itself and to all reachable nodes."""
        distances = self._core.distances(self._ids[source], method)
        return {self._nodes[index]: cost for index, cost in distances}

    def all_pairs_distances(
        self, *, method: Method = "auto"
    ) -> Iterator[tuple[_K, dict[_K, float]]]:
        """Stream one source row at a time without retaining a dense result."""
        for source in self._nodes:
            yield source, self.distances(source, method=method)


def _dense_size(nodes: object) -> int | None:
    if isinstance(nodes, range) and nodes.start == 0 and nodes.step == 1:
        return len(nodes)
    return None


def from_edges(
    edges: Iterable[tuple[_K, _K] | tuple[_K, _K, float]],
    *,
    directed: bool = False,
    nodes: Iterable[_K] = (),
) -> Graph[_K]:
    """Build a snapshot once. Pairs have weight one and triples carry a weight."""
    core, ids = CoreGraph.from_edges(edges, nodes, directed, _dense_size(nodes))
    return Graph(ids, core, directed=directed)
