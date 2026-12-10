from typing import TYPE_CHECKING, Self

from neomodel import StructuredNode, StructuredRel

if TYPE_CHECKING:

    class Node(StructuredNode):
        def save(self) -> Self: ...
        def delete(self) -> bool: ...

    class Rel(StructuredRel):
        def __init__(self, **properties: object) -> None: ...
        def save(self) -> Self: ...
else:
    Node = StructuredNode
    Rel = StructuredRel
