"""Typed algorithms for rooted trees."""

from collections.abc import Hashable, Iterable
from typing import Generic, TypeVar

from ._native import CoreTree

_K = TypeVar("_K", bound=Hashable)
_P = TypeVar("_P", bound=Hashable)

__all__ = ["Tree", "from_edges"]


class Tree(Generic[_K]):
    """A rooted tree indexed once for repeated parent and subtree queries."""

    __slots__ = ("_core", "_ids", "_nodes", "_root")

    def __init__(self, ids: dict[_K, int], core: CoreTree, root: _K) -> None:
        self._ids = ids
        self._nodes = tuple(ids)
        self._core = core
        self._root = root

    @property
    def root(self) -> _K:
        return self._root

    def __len__(self) -> int:
        return len(self._nodes)

    def __contains__(self, node: object) -> bool:
        return node in self._ids

    def parent(self, node: _K) -> _K | None:
        index = self._core.parent(self._ids[node])
        return None if index is None else self._nodes[index]

    def children(self, node: _K) -> tuple[_K, ...]:
        indices = self._core.children(self._ids[node])
        return tuple(map(self._nodes.__getitem__, indices))

    def depth(self, node: _K) -> int:
        return self._core.depth(self._ids[node])

    def height(self) -> int:
        return self._core.height()

    def preorder(self) -> tuple[_K, ...]:
        return self.subtree(self._root)

    def postorder(self) -> tuple[_K, ...]:
        indices = self._core.postorder()
        return tuple(map(self._nodes.__getitem__, indices))

    def diameter(self) -> tuple[_K, ...]:
        """Return a longest undirected path in the tree."""
        indices = self._core.diameter()
        return tuple(map(self._nodes.__getitem__, indices))

    def is_isomorphic(self, other: "Tree[_P]") -> bool:
        """Compare rooted shapes, ignoring labels and sibling order."""
        return self._core.is_isomorphic(other._core)

    def subtree(self, node: _K) -> tuple[_K, ...]:
        """Return the node and its descendants in preorder."""
        indices = self._core.subtree(self._ids[node])
        return tuple(map(self._nodes.__getitem__, indices))

    def ancestors(self, node: _K) -> tuple[_K, ...]:
        """Return strict ancestors in closest-parent-first order."""
        indices = self._core.ancestors(self._ids[node])
        return tuple(map(self._nodes.__getitem__, indices))

    def leaves(self) -> tuple[_K, ...]:
        indices = self._core.leaves()
        return tuple(map(self._nodes.__getitem__, indices))

    def is_ancestor(self, ancestor: _K, node: _K) -> bool:
        """Return whether node lies in ancestor's subtree, including itself."""
        return self._core.is_ancestor(self._ids[ancestor], self._ids[node])

    def lca(self, a: _K, b: _K) -> _K:
        index = self._core.lca(self._ids[a], self._ids[b])
        return self._nodes[index]

    def distance(self, a: _K, b: _K) -> int:
        return self._core.distance(self._ids[a], self._ids[b])

    def path(self, a: _K, b: _K) -> tuple[_K, ...]:
        indices = self._core.path(self._ids[a], self._ids[b])
        return tuple(map(self._nodes.__getitem__, indices))


def from_edges(edges: Iterable[tuple[_K, _K]], *, root: _K) -> Tree[_K]:
    """Build a rooted tree from parent-child pairs."""
    ids: dict[_K, int] = {root: 0}
    add = ids.setdefault
    indexed: list[tuple[int, int]] = []
    for parent, child in edges:
        source = add(parent, len(ids))
        target = add(child, len(ids))
        indexed.append((source, target))

    if None in ids:
        raise ValueError("None is reserved for the missing parent of the root.")

    core = CoreTree(len(ids), 0, indexed)
    return Tree(ids, core, root)
