from collections.abc import AsyncIterable, AsyncIterator, Iterable
from itertools import islice
from typing import Generic, TypeVar

from neomodel import AsyncStructuredNode, AsyncStructuredRel, adb
from neomodel.properties import Property

from .._internal.edge import Edge, MissingEndpoint, MissingEndpoints, Report
from .._internal.plan import CONSTRAINTS, Field, build_plan, require_endpoints
from .rel import To, ZeroOrMore

__all__ = ["Edge", "Edges", "MissingEndpoint", "MissingEndpoints", "Report"]

_S = TypeVar("_S")
_T = TypeVar("_T")
_R = TypeVar("_R", bound=AsyncStructuredRel)
_N = TypeVar("_N", bound=AsyncStructuredNode)
_Item = TypeVar("_Item")


class Edges(Generic[_S, _T, _R]):
    """Prepare a keyed import for one outgoing relationship."""

    def __init__(
        self,
        relation: To[_N, _R],
        *,
        source: Property[_S],
        target: Property[_T],
        key: Field,
    ) -> None:
        self._plan = build_plan(relation, source, target, key, ZeroOrMore)

    async def merge(
        self,
        edges: Iterable[Edge[_S, _T, _R]] | AsyncIterable[Edge[_S, _T, _R]],
        *,
        batch_size: int = 500,
    ) -> Report:
        """Commit each batch separately, rolling back a batch with missing endpoints."""
        if batch_size < 1:
            raise ValueError("batch_size must be positive.")
        report = Report(written=0, batches=0)
        async for part in _batches(edges, batch_size):
            if not report.batches:
                # Neomodel does not type its result row values.
                constraints, _ = await adb.cypher_query(CONSTRAINTS)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
                self._plan.check_constraints(constraints)  # pyright: ignore[reportUnknownArgumentType]
            rows = self._plan.prepare(part)
            async with adb.write_transaction:
                missing, _ = await adb.cypher_query(self._plan.query, {"rows": rows})  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
                require_endpoints(missing, rows, report)  # pyright: ignore[reportUnknownArgumentType]
            report = Report(report.written + len(rows), report.batches + 1)
        return report


async def _batches(
    items: Iterable[_Item] | AsyncIterable[_Item], size: int
) -> AsyncIterator[list[_Item]]:
    if isinstance(items, AsyncIterable):
        part: list[_Item] = []
        async for item in items:
            part.append(item)
            if len(part) == size:
                yield part
                part = []
        if part:
            yield part
        return

    iterator = iter(items)
    while part := list(islice(iterator, size)):
        yield part
