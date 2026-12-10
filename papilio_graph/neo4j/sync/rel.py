from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Generic, Protocol, Self, TypeVar, overload

from neomodel import (
    NodeSet,
    Q,
    RelationshipManager,
    StructuredNode,
    StructuredRel,
)
from neomodel import One as One
from neomodel import OneOrMore as OneOrMore
from neomodel import Relationship as Either
from neomodel import RelationshipFrom as RelationshipFrom
from neomodel import RelationshipTo as RelationshipTo
from neomodel import ZeroOrMore as ZeroOrMore
from neomodel import ZeroOrOne as ZeroOrOne

__all__ = [
    "Either",
    "Links",
    "One",
    "OneOrMore",
    "RelationshipFrom",
    "RelationshipTo",
    "To",
    "ZeroOrMore",
    "ZeroOrOne",
]

_N = TypeVar("_N", bound=StructuredNode)
_R = TypeVar("_R", bound=StructuredRel)
_M = TypeVar("_M", bound=StructuredRel)
_T = TypeVar("_T", bound=StructuredNode)


class Links(Protocol[_N, _R]):
    def all(self) -> list[_N]: ...
    def single(self) -> _N | None: ...
    def get(self, **criteria: object) -> _N: ...
    def get_or_none(self, **criteria: object) -> _N | None: ...
    def get_len(self) -> int: ...
    def check_bool(self) -> bool: ...
    def __iter__(self) -> Iterator[_N]: ...
    def match(self, **criteria: object) -> NodeSet[_N]: ...
    def filter(self, *conditions: Q, **criteria: object) -> NodeSet[_N]: ...
    def exclude(self, *conditions: Q, **criteria: object) -> NodeSet[_N]: ...
    def order_by(self, *fields: str) -> NodeSet[_N]: ...
    def connect(
        self, node: _N, properties: dict[str, object] | None = None
    ) -> _R | None: ...
    def relationship(self, node: _N) -> _R | None: ...
    def all_relationships(self, node: _N) -> list[_R]: ...
    def is_connected(self, node: _N) -> bool: ...
    def disconnect(self, node: _N) -> None: ...
    def disconnect_all(self) -> None: ...
    def reconnect(self, old_node: _N, new_node: _N) -> None: ...
    def replace(
        self, node: _N, properties: dict[str, object] | None = None
    ) -> None: ...


class _Link(Generic[_N, _R]):
    # Neomodel itself puts its native manager in the node's instance dictionary.
    # Only the type checker needs a descriptor to see that instance attribute.
    if TYPE_CHECKING:

        @overload
        def __get__(self, node: None, owner: type[StructuredNode]) -> Self: ...
        @overload
        def __get__(
            self, node: StructuredNode, owner: type[StructuredNode]
        ) -> Links[_N, _R]: ...
        def __get__(
            self, node: StructuredNode | None, owner: type[StructuredNode]
        ) -> Self | Links[_N, _R]: ...


class To(_Link[_N, _R], RelationshipTo):
    @overload
    def __init__(
        self: To[_T, StructuredRel],
        target: type[_T],
        label: str,
        *,
        model: None = None,
        cardinality: type[RelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None: ...
    @overload
    def __init__(
        self: To[_T, _M],
        target: type[_T],
        label: str,
        *,
        model: type[_M],
        cardinality: type[RelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None: ...
    def __init__(
        self,
        target: type[_N],
        label: str,
        *,
        model: type[StructuredRel] | None = None,
        cardinality: type[RelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None:
        super().__init__(target, label, cardinality, model, exclusion_group)
