from typing import TYPE_CHECKING, Generic, TypeVar

from neomodel import (
    AliasProperty as Alias,
)
from neomodel import (
    ArrayProperty as Array,
)
from neomodel import (
    BooleanProperty,
    DateProperty,
    DateTimeFormatProperty,
    DateTimeNeo4jFormatProperty,
    DateTimeProperty,
    EmailProperty,
    FloatProperty,
    IntegerProperty,
    NormalizedProperty,
    RegexProperty,
    StringProperty,
    UniqueIdProperty,
)
from neomodel import (
    FulltextIndex as FulltextIndex,
)
from neomodel import (
    JSONProperty as Json,
)
from neomodel import (
    VectorIndex as VectorIndex,
)
from neomodel.properties import Property as Property

__all__ = [
    "Alias",
    "Array",
    "Bool",
    "Date",
    "DateTime",
    "DateTimeFormat",
    "DateTimeNeo4j",
    "Email",
    "Float",
    "FulltextIndex",
    "Int",
    "Json",
    "Normalized",
    "Property",
    "Regex",
    "Str",
    "Uid",
    "VectorIndex",
]

if TYPE_CHECKING:
    from datetime import date, datetime

    _V = TypeVar("_V")

    class _Writable(Generic[_V]):
        # Native fields are replaced by values on instances, not on the class.
        def __set__(self, instance: object, value: _V) -> None: ...

    class Str(StringProperty, _Writable[str]): ...

    class Bool(BooleanProperty, _Writable[bool]): ...

    class Int(IntegerProperty, _Writable[int]): ...

    class Float(FloatProperty, _Writable[float]): ...

    class Date(DateProperty, _Writable[date]): ...

    class DateTime(DateTimeProperty, _Writable[datetime]): ...

    class DateTimeFormat(DateTimeFormatProperty, _Writable[datetime]): ...

    class DateTimeNeo4j(DateTimeNeo4jFormatProperty, _Writable[datetime]): ...

    class Email(EmailProperty, _Writable[str]): ...

    class Normalized(NormalizedProperty, _Writable[str]): ...

    class Regex(RegexProperty, _Writable[str]): ...

    class Uid(UniqueIdProperty, _Writable[str]): ...
else:
    Str = StringProperty
    Bool = BooleanProperty
    Int = IntegerProperty
    Float = FloatProperty
    Date = DateProperty
    DateTime = DateTimeProperty
    DateTimeFormat = DateTimeFormatProperty
    DateTimeNeo4j = DateTimeNeo4jFormatProperty
    Email = EmailProperty
    Normalized = NormalizedProperty
    Regex = RegexProperty
    Uid = UniqueIdProperty
