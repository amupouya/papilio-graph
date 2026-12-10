from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, TypeAlias, TypeGuard, overload

from neomodel import FulltextIndex, VectorIndex

from .cypher import load_query

Kind: TypeAlias = Literal["RANGE", "UNIQUE", "FULLTEXT", "VECTOR"]
Entity: TypeAlias = Literal["NODE", "RELATIONSHIP"]
Status: TypeAlias = Literal["missing", "unchanged", "conflict"]
Option: TypeAlias = str | int | bool

INDEXES = load_query("indexes.cypher")
CONSTRAINTS = load_query("constraints.cypher")


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    kind: Kind
    entity: Entity
    label: str
    property: str
    options: tuple[tuple[str, Option], ...] = ()


@dataclass(frozen=True, slots=True)
class Change:
    rule: Rule
    status: Status
    existing_name: str | None = None
    state: str | None = None
    differences: tuple[str, ...] = ()


class _Property(Protocol):
    @property
    def index(self) -> bool: ...
    @property
    def unique_index(self) -> bool: ...
    @property
    def fulltext_index(self) -> FulltextIndex | None: ...
    @property
    def vector_index(self) -> VectorIndex | None: ...
    def get_db_property_name(self, key: str, /) -> str: ...


class _Relationship(Protocol):
    @property
    def definition(self) -> Mapping[str, object]: ...


class _Properties(Protocol):
    @overload
    def __call__(
        self, *, aliases: Literal[False], rels: Literal[False]
    ) -> Mapping[str, _Property]: ...
    @overload
    def __call__(
        self, *, aliases: Literal[False], properties: Literal[False]
    ) -> Mapping[str, _Relationship]: ...


def _properties(model: type[object]) -> _Properties:
    # Neomodel's model base is created dynamically by its metaclass.
    return getattr(model, "defined_properties")


def _fields(model: type[object], entity: Entity, label: str) -> list[Rule]:
    entries: list[Rule] = []
    for attribute, field in _properties(model)(aliases=False, rels=False).items():
        prop = field.get_db_property_name(attribute)
        suffix = f"{label}_{prop}"
        if field.index:
            entries.append(Rule(f"index_{suffix}", "RANGE", entity, label, prop))
        elif field.unique_index:
            entries.append(
                Rule(f"constraint_unique_{suffix}", "UNIQUE", entity, label, prop)
            )
        if (fulltext := field.fulltext_index) is not None:
            options = (
                ("fulltext.analyzer", fulltext.analyzer),
                ("fulltext.eventually_consistent", fulltext.eventually_consistent),
            )
            entries.append(
                Rule(
                    f"fulltext_index_{suffix}", "FULLTEXT", entity, label, prop, options
                )
            )
        if (vector := field.vector_index) is not None:
            options = (
                ("vector.dimensions", vector.dimensions),
                ("vector.similarity_function", vector.similarity_function.lower()),
            )
            entries.append(
                Rule(f"vector_index_{suffix}", "VECTOR", entity, label, prop, options)
            )
    return entries


def rules(models: Sequence[type[object]]) -> tuple[Rule, ...]:
    expected: dict[str, Rule] = {}
    for model in models:
        label: object = getattr(model, "__label__", None)
        if not isinstance(label, str):
            raise ValueError(f"{model.__name__} must declare a concrete node label.")
        declared = _fields(model, "NODE", label)
        for relation in _properties(model)(aliases=False, properties=False).values():
            definition = relation.definition
            rel_model = definition.get("model")
            if rel_model is None:
                continue
            rel_type = definition.get("relation_type")
            if not isinstance(rel_model, type) or not isinstance(rel_type, str):
                raise ValueError(
                    f"{model.__name__} has an invalid relationship definition."
                )
            declared.extend(_fields(rel_model, "RELATIONSHIP", rel_type))
        for item in declared:
            previous = expected.setdefault(item.name, item)
            if previous != item:
                raise ValueError(f"Models disagree on the schema object {item.name!r}.")
    return tuple(expected.values())


@dataclass(frozen=True, slots=True)
class _Current:
    name: str
    kind: str
    entity: str
    labels: tuple[str, ...]
    properties: tuple[str, ...]
    state: str | None
    options: Mapping[object, object]


_Shape: TypeAlias = tuple[str, str, tuple[str, ...], tuple[str, ...]]


def _is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def _is_mapping(value: object) -> TypeGuard[Mapping[object, object]]:
    return isinstance(value, Mapping)


def _names(value: object) -> tuple[str, ...]:
    if value is None:  # Neo4j's token lookup indexes have no property scope.
        return ()
    if not _is_list(value):
        raise TypeError("Neo4j returned invalid schema labels or property names.")
    names = tuple(item for item in value if isinstance(item, str))
    if len(names) != len(value):
        raise TypeError("Neo4j returned a non-string schema label or property name.")
    return names


def _current(row: Sequence[object]) -> _Current:
    name, kind, entity, labels, properties, state, options = row
    if not (
        isinstance(name, str) and isinstance(kind, str) and isinstance(entity, str)
    ):
        raise TypeError("Neo4j returned an invalid schema object.")
    if kind.endswith("UNIQUENESS") or kind in {"NODE_KEY", "RELATIONSHIP_KEY"}:
        kind = "UNIQUE"
    raw: Mapping[object, object] = options if _is_mapping(options) else {}
    config = raw.get("indexConfig")
    normalized: Mapping[object, object] = config if _is_mapping(config) else {}
    return _Current(
        name,
        kind,
        entity,
        _names(labels),
        _names(properties),
        state if isinstance(state, str) else None,
        normalized,
    )


def _differences(rule: Rule, current: _Current) -> tuple[str, ...]:
    differences: list[str] = []
    for key, expected in rule.options:
        actual = current.options.get(key)
        if key == "vector.similarity_function" and isinstance(actual, str):
            actual = actual.lower()
        if type(actual) is not type(expected) or actual != expected:
            differences.append(f"{key}: expected {expected!r}, found {actual!r}")
    if current.state == "FAILED":
        differences.append("state: FAILED")
    return tuple(differences)


def review(
    expected: Sequence[Rule], rows: Sequence[Sequence[object]]
) -> tuple[Change, ...]:
    by_shape: dict[_Shape, list[_Current]] = {}
    by_name: dict[str, _Current] = {}
    for row in rows:
        live = _current(row)
        shape = (live.kind, live.entity, live.labels, live.properties)
        by_shape.setdefault(shape, []).append(live)
        by_name[live.name] = live

    changes: list[Change] = []
    for rule in expected:
        labels, properties = (rule.label,), (rule.property,)
        matches = by_shape.get((rule.kind, rule.entity, labels, properties), ())
        if matches:
            ranked = [(_differences(rule, item), item) for item in matches]
            differences, item = min(ranked, key=lambda match: len(match[0]))
            status: Status = "conflict" if differences else "unchanged"
            changes.append(Change(rule, status, item.name, item.state, differences))
        elif (named := by_name.get(rule.name)) is not None:
            scope = f"{', '.join(named.labels)} ({', '.join(named.properties)})"
            reason = f"name already in use by {named.kind} on {scope}"
            changes.append(Change(rule, "conflict", named.name, named.state, (reason,)))
        elif rule.kind == "UNIQUE" and (
            blocking := by_shape.get(("RANGE", rule.entity, labels, properties))
        ):
            item = blocking[0]
            changes.append(
                Change(
                    rule,
                    "conflict",
                    item.name,
                    item.state,
                    ("range index already exists on the same property",),
                )
            )
        else:
            changes.append(Change(rule, "missing"))
    return tuple(changes)
