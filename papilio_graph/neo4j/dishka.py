"""Application-scoped connections using the optional Dishka extra."""

from collections.abc import AsyncIterator, Iterator

from neomodel.async_.database import AsyncDatabase
from neomodel.sync_.database import Database

from . import aio, sync

try:
    from dishka import Provider, Scope
except ModuleNotFoundError as exc:
    if exc.name != "dishka":
        raise
    raise ImportError(
        "Install 'papilio-graph[neo4j-dishka]' to use connection providers."
    ) from exc

__all__ = ["AsyncConnectionProvider", "AsyncDatabase", "ConnectionProvider", "Database"]


class ConnectionProvider(Provider):
    """Own one synchronous Neomodel connection in APP scope."""

    def __init__(self, url: str) -> None:
        super().__init__(scope=Scope.APP)

        def database() -> Iterator[Database]:
            with sync.connect(url) as db:
                yield db

        self.provide(database)


class AsyncConnectionProvider(Provider):
    """Own one asynchronous Neomodel connection in APP scope."""

    def __init__(self, url: str) -> None:
        super().__init__(scope=Scope.APP)

        async def database() -> AsyncIterator[AsyncDatabase]:
            async with aio.connect(url) as db:
                yield db

        self.provide(database)
