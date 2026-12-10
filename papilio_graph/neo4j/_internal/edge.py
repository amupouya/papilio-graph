from dataclasses import dataclass
from typing import Generic, TypeVar

_S = TypeVar("_S", covariant=True)
_T = TypeVar("_T", covariant=True)
_R = TypeVar("_R", covariant=True)


@dataclass(frozen=True, slots=True)
class Edge(Generic[_S, _T, _R]):
    source: _S
    target: _T
    data: _R


@dataclass(frozen=True, slots=True)
class Report:
    written: int
    batches: int


@dataclass(frozen=True, slots=True)
class MissingEndpoint:
    row: int
    key: object
    source: object
    target: object
    missing_source: bool
    missing_target: bool


class MissingEndpoints(ValueError):
    def __init__(self, report: Report, rows: tuple[MissingEndpoint, ...]) -> None:
        self.report = report
        self.rows = rows
        super().__init__(
            f"{len(rows)} row(s) reference missing endpoints "
            f"in batch {report.batches + 1}."
        )
