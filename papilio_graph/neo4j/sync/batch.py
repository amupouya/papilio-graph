from collections.abc import Iterable
from itertools import islice
from typing import Generic, TypeVar

from neomodel import StructuredNode, StructuredRel, db
from neomodel.properties import Property

from .._internal.edge import Edge, MissingEndpoint, MissingEndpoints, Report
from .._internal.plan import CONSTRAINTS, Field, build_plan, require_endpoints
from .rel import To, ZeroOrMore

__all__ = ["Edge", "Edges", "MissingEndpoint", "MissingEndpoints", "Report"]

_S = TypeVar("_S")
_T = TypeVar("_T")
_R = TypeVar("_R", bound=StructuredRel)
_N = TypeVar("_N", bound=StructuredNode)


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

    def merge(
        self, edges: Iterable[Edge[_S, _T, _R]], *, batch_size: int = 500
    ) -> Report:
        """Commit each batch separately, rolling back a batch with missing endpoints."""
        if batch_size < 1:
            raise ValueError("batch_size must be positive.")
        report = Report(written=0, batches=0)
        iterator = iter(edges)
        while part := list(islice(iterator, batch_size)):
            if not report.batches:
                # Neomodel does not type its result row values.
                constraints, _ = db.cypher_query(CONSTRAINTS)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
                self._plan.check_constraints(constraints)  # pyright: ignore[reportUnknownArgumentType]
            rows = self._plan.prepare(part)
            with db.write_transaction:
                missing, _ = db.cypher_query(self._plan.query, {"rows": rows})  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
                require_endpoints(missing, rows, report)  # pyright: ignore[reportUnknownArgumentType]
            report = Report(report.written + len(rows), report.batches + 1)
        return report
