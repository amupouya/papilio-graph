from asyncio import run
from socket import socket

import pytest
from neo4j.exceptions import ServiceUnavailable

from papilio_graph.neo4j import aio, sync


def test_sync_app_scope_opens_one_connection_and_closes_it(url: str) -> None:
    pytest.importorskip("dishka")
    from dishka import make_container

    from papilio_graph.neo4j.dishka import ConnectionProvider, Database

    container = make_container(ConnectionProvider(url))
    assert sync.db.driver is None
    try:
        db = container.get(Database)
        driver = db.driver
        assert driver is not None
        with container() as request:
            assert request.get(Database) is db
        assert db.driver is driver
        assert driver.execute_query("RETURN 1 AS ok").records[0]["ok"] == 1
    finally:
        container.close()
    assert sync.db.driver is None


def test_async_app_scope_opens_one_connection_and_closes_it(url: str) -> None:
    run(check_async_provider(url))


async def check_async_provider(url: str) -> None:
    pytest.importorskip("dishka")
    from dishka import make_async_container

    from papilio_graph.neo4j.dishka import AsyncConnectionProvider, AsyncDatabase

    container = make_async_container(AsyncConnectionProvider(url))
    assert aio.db.driver is None
    try:
        db = await container.get(AsyncDatabase)
        driver = db.driver
        assert driver is not None
        async with container() as request:
            assert await request.get(AsyncDatabase) is db
        assert db.driver is driver
        probe = await driver.execute_query("RETURN 1 AS ok")
        assert probe.records[0]["ok"] == 1
    finally:
        await container.close()
    assert aio.db.driver is None


def test_unreachable_provider_startup_releases_driver() -> None:
    pytest.importorskip("dishka")
    from dishka import make_container

    from papilio_graph.neo4j.dishka import ConnectionProvider, Database

    with socket() as unused:
        unused.bind(("127.0.0.1", 0))
        address = str(unused.getsockname()[1])
        url = f"bolt://neo4j:unused-test-password@127.0.0.1:{address}"
        container = make_container(ConnectionProvider(url))
        try:
            with pytest.raises(ServiceUnavailable):
                container.get(Database)
            assert sync.db.driver is None
        finally:
            container.close()
