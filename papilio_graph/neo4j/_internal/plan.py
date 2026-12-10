from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from operator import attrgetter
from string import Template
from typing import Protocol, TypedDict

from neomodel import AsyncStructuredRel, StructuredRel
from neomodel.util import escape_identifier

from .cypher import load_query
from .edge import Edge, MissingEndpoint, MissingEndpoints, Report

CONSTRAINTS = load_query("edge_constraints.cypher")
# The template fills escaped identifiers only. Dollar doubling preserves $rows.
_MERGE = Template(load_query("merge_edges.cypher"))


class Field(Protocol):
    name: str | None
    required: bool

    @property
    def owner(self) -> object: ...

    def get_db_property_name(self, attribute: str, /) -> str: ...
    def deflate(self, value: object, /) -> object: ...


class Relation(Protocol):
    @property
    def definition(self) -> Mapping[str, object]: ...

    @property
    def manager(self) -> object: ...

    def lookup_node_class(self) -> None: ...


class Row(TypedDict):
    offset: int
    source: object
    target: object
    key: object
    props: dict[str, object]


@dataclass(frozen=True, slots=True)
class _Writer:
    name: str
    stored: str
    get: Callable[[object], object]
    field: Field


def _writer(field: Field) -> _Writer:
    name = field.name
    if not name:
        raise ValueError("An edge import property must be declared on its model.")
    stored = field.get_db_property_name(name)
    return _Writer(name, stored, attrgetter(name), field)


def _identity(field: _Writer, value: object) -> object:
    if value is None:
        raise ValueError(f"Edge import key {field.name!r} cannot be null.")
    result = field.field.deflate(value)
    if result is None:
        raise ValueError(f"Edge import key {field.name!r} cannot be null.")
    return result


def build_plan(
    relation: Relation, source: Field, target: Field, key: Field, manager: object
) -> "Plan":
    relation.lookup_node_class()
    definition = relation.definition
    source_owner = source.owner
    target_owner = target.owner
    model = definition.get("model")
    relation_type = definition.get("relation_type")
    if not isinstance(model, type) or not issubclass(
        model, (StructuredRel, AsyncStructuredRel)
    ):
        raise ValueError("An edge import requires a Neomodel relationship model.")
    if not isinstance(source_owner, type) or not any(
        relation is value
        for cls in source_owner.__mro__
        for value in vars(cls).values()
    ):
        raise ValueError(
            "The source key must belong to the node declaring the relationship."
        )
    if target_owner is not definition.get("node_class"):
        raise ValueError(
            "The target key must belong to the relationship's target node."
        )
    if relation.manager is not manager or definition.get("exclusion_group") is not None:
        raise ValueError("Batch imports require an unrestricted outgoing relationship.")
    source_label: object = getattr(source_owner, "__label__", None)
    target_label: object = getattr(target_owner, "__label__", None)
    if not (
        isinstance(source_label, str)
        and isinstance(target_label, str)
        and isinstance(relation_type, str)
    ):
        raise ValueError(
            "Edge imports require declared node labels and relationship type."
        )
    fields: Mapping[str, Field] = model.defined_properties(aliases=False, rels=False)
    return Plan(
        source_label=source_label,
        target_label=target_label,
        relation_type=relation_type,
        model=model,
        fields=fields,
        source=source,
        target=target,
        key=key,
    )


class Plan:
    def __init__(
        self,
        *,
        source_label: str,
        target_label: str,
        relation_type: str,
        model: type[object],
        fields: Mapping[str, Field],
        source: Field,
        target: Field,
        key: Field,
    ) -> None:
        self._model = model
        self._source = _writer(source)
        self._target = _writer(target)
        self._key = _writer(key)
        if fields.get(self._key.name) is not key:
            raise ValueError("The edge key must be declared on the relationship model.")
        self._writers = tuple(
            _writer(field) for field in fields.values() if field is not key
        )
        if any(field.stored == self._key.stored for field in self._writers):
            raise ValueError("Another relationship property maps to the edge key.")
        self._constraints = frozenset(
            (
                ("NODE", source_label, self._source.stored),
                ("NODE", target_label, self._target.stored),
                ("RELATIONSHIP", relation_type, self._key.stored),
            )
        )
        self.query = _MERGE.substitute(
            source_label=escape_identifier(source_label),
            source_key=escape_identifier(self._source.stored),
            target_label=escape_identifier(target_label),
            target_key=escape_identifier(self._target.stored),
            relation_type=escape_identifier(relation_type),
            edge_key=escape_identifier(self._key.stored),
        )

    def check_constraints(self, rows: Sequence[Sequence[object]]) -> None:
        present = {tuple(row) for row in rows}
        missing = sorted(self._constraints - present)
        if missing:
            names = ", ".join(f"{kind} {label}.{key}" for kind, label, key in missing)
            raise ValueError(
                f"Install uniqueness constraints before importing edges: {names}"
            )

    def prepare(self, edges: Sequence[Edge[object, object, object]]) -> list[Row]:
        keys: set[object] = set()
        rows: list[Row] = []
        for offset, edge in enumerate(edges):
            if not isinstance(edge.data, self._model):
                raise TypeError(
                    f"Expected relationship data of type {self._model.__name__}."
                )
            key = _identity(self._key, self._key.get(edge.data))
            if key in keys:
                raise ValueError(f"Repeated edge key in one batch: {key!r}.")
            keys.add(key)
            properties: dict[str, object] = {}
            for writer in self._writers:
                value = writer.get(edge.data)
                if value is None and writer.field.required:
                    raise ValueError(
                        f"Required relationship property {writer.name!r} is missing."
                    )
                properties[writer.stored] = (
                    None if value is None else writer.field.deflate(value)
                )
            rows.append(
                Row(
                    offset=offset,
                    source=_identity(self._source, edge.source),
                    target=_identity(self._target, edge.target),
                    key=key,
                    props=properties,
                )
            )
        return rows


def require_endpoints(
    missing: Sequence[Sequence[object]], rows: Sequence[Row], report: Report
) -> None:
    if not missing:
        return
    issues: list[MissingEndpoint] = []
    for offset, source, target in missing:
        if (
            not isinstance(offset, int)
            or not isinstance(source, bool)
            or not isinstance(target, bool)
        ):
            raise TypeError("Invalid endpoint status returned by Neo4j.")
        row = rows[offset]
        issue = MissingEndpoint(
            report.written + offset + 1,
            row["key"],
            row["source"],
            row["target"],
            source,
            target,
        )
        issues.append(issue)
    raise MissingEndpoints(report, tuple(issues))
