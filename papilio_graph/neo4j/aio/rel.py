from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Generic, Protocol, Self, TypeVar, overload

from neomodel import (
    AsyncNodeSet,
    AsyncRelationshipManager,
    AsyncStructuredNode,
    AsyncStructuredRel,
    Q,
)
from neomodel import AsyncOne as One
from neomodel import AsyncOneOrMore as OneOrMore
from neomodel import AsyncRelationship as Either
from neomodel import AsyncRelationshipFrom as RelationshipFrom
from neomodel import AsyncRelationshipTo as RelationshipTo
from neomodel import AsyncZeroOrMore as ZeroOrMore
from neomodel import AsyncZeroOrOne as ZeroOrOne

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

_N = TypeVar("_N", bound=AsyncStructuredNode)
_R = TypeVar("_R", bound=AsyncStructuredRel)
_M = TypeVar("_M", bound=AsyncStructuredRel)
_T = TypeVar("_T", bound=AsyncStructuredNode)


class Links(Protocol[_N, _R]):
    async def all(self) -> list[_N]: ...
    async def single(self) -> _N | None: ...
    async def get(self, **criteria: object) -> _N: ...
    async def get_or_none(self, **criteria: object) -> _N | None: ...
    async def get_len(self) -> int: ...
    async def check_bool(self) -> bool: ...
    def __aiter__(self) -> AsyncIterator[_N]: ...
    def match(self, **criteria: object) -> AsyncNodeSet[_N]: ...
    def filter(self, *conditions: Q, **criteria: object) -> AsyncNodeSet[_N]: ...
    def exclude(self, *conditions: Q, **criteria: object) -> AsyncNodeSet[_N]: ...
    def order_by(self, *fields: str) -> AsyncNodeSet[_N]: ...
    async def connect(
        self, node: _N, properties: dict[str, object] | None = None
    ) -> _R | None: ...
    async def relationship(self, node: _N) -> _R | None: ...
    async def all_relationships(self, node: _N) -> list[_R]: ...
    async def is_connected(self, node: _N) -> bool: ...
    async def disconnect(self, node: _N) -> None: ...
    async def disconnect_all(self) -> None: ...
    async def reconnect(self, old_node: _N, new_node: _N) -> None: ...
    async def replace(
        self, node: _N, properties: dict[str, object] | None = None
    ) -> None: ...


class _Link(Generic[_N, _R]):
    # Neomodel itself puts its native manager in the node's instance dictionary.
    # Only the type checker needs a descriptor to see that instance attribute.
    if TYPE_CHECKING:

        @overload
        def __get__(self, node: None, owner: type[AsyncStructuredNode]) -> Self: ...
        @overload
        def __get__(
            self, node: AsyncStructuredNode, owner: type[AsyncStructuredNode]
        ) -> Links[_N, _R]: ...
        def __get__(
            self, node: AsyncStructuredNode | None, owner: type[AsyncStructuredNode]
        ) -> Self | Links[_N, _R]: ...


class To(_Link[_N, _R], RelationshipTo):
    @overload
    def __init__(
        self: To[_T, AsyncStructuredRel],
        target: type[_T],
        label: str,
        *,
        model: None = None,
        cardinality: type[AsyncRelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None: ...
    @overload
    def __init__(
        self: To[_T, _M],
        target: type[_T],
        label: str,
        *,
        model: type[_M],
        cardinality: type[AsyncRelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None: ...
    def __init__(
        self,
        target: type[_N],
        label: str,
        *,
        model: type[AsyncStructuredRel] | None = None,
        cardinality: type[AsyncRelationshipManager] = ZeroOrMore,
        exclusion_group: str | None = None,
    ) -> None:
        super().__init__(target, label, cardinality, model, exclusion_group)
