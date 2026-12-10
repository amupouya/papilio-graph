from typing import TYPE_CHECKING, Self

from neomodel import AsyncStructuredNode, AsyncStructuredRel

if TYPE_CHECKING:

    class Node(AsyncStructuredNode):
        async def save(self) -> Self: ...
        async def delete(self) -> bool: ...

    class Rel(AsyncStructuredRel):
        def __init__(self, **properties: object) -> None: ...
        async def save(self) -> Self: ...
else:
    Node = AsyncStructuredNode
    Rel = AsyncStructuredRel
