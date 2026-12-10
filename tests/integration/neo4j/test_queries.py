from asyncio import run
from uuid import uuid4

import pytest
from neo4j.exceptions import ResultConsumedError
from neo4j.graph import Path as NativePath

from papilio_graph.neo4j import aio, sync

from .guides import AsyncAbout, AsyncGuide, SyncAbout, SyncGuide
from .topics import AsyncTopic, SyncTopic

PATHS = """
MATCH p = (source {slug: $source})-[left]->(topic)<-[right]-(target)
WHERE type(left) = $edge AND type(right) = $edge
  AND target.slug STARTS WITH $prefix AND target <> source
  AND right.weight >= $min_weight
RETURN p AS path, target.slug AS slug, length(p) AS hops
"""

ROWS = "UNWIND range(1, $count) AS number RETURN number ORDER BY number"


def test_sync_path_retains_models_and_stream_closes_on_early_exit(url: str) -> None:
    prefix = uuid4().hex
    source_slug, peer_slug, weak_slug = (
        f"{prefix}-{suffix}" for suffix in ("s", "p", "w")
    )

    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            with db.transaction:
                topic = SyncTopic(slug=prefix).save()
                source = SyncGuide(slug=source_slug).save()
                peer = SyncGuide(slug=peer_slug).save()
                weak = SyncGuide(slug=weak_slug).save()
                source.topics.connect(topic, {"weight": 0.9})
                peer.topics.connect(topic, {"weight": 0.8})
                weak.topics.connect(topic, {"weight": 0.2})

            result = driver.execute_query(
                PATHS,
                source=source_slug,
                prefix=prefix,
                edge="PAPILIO_SYNC_ABOUT",
                min_weight=0.8,
            )
            (record,) = result.records
            native_path: object = record["path"]
            assert isinstance(native_path, NativePath)
            path = sync.Path(native_path)
            assert record["slug"] == peer_slug and record["hops"] == len(path) == 2
            assert [type(node) for node in path.nodes] == [
                SyncGuide,
                SyncTopic,
                SyncGuide,
            ]
            assert path.start_node == source and path.end_node == peer
            first, second = path.relationships
            assert isinstance(first, SyncAbout) and first.weight == 0.9
            assert isinstance(second, SyncAbout) and second.weight == 0.8

            # Neo4j 6.1 does not annotate its native session configuration.
            with driver.session(fetch_size=2) as session:  # pyright: ignore[reportUnknownMemberType]
                stream = session.run(ROWS, count=20)
                values = [next(stream)["number"] for _ in range(3)]
                assert values == [1, 2, 3]
            with pytest.raises(ResultConsumedError):
                next(stream)
            assert driver.execute_query("RETURN 1 AS ok").records[0]["ok"] == 1
        finally:
            driver.execute_query(
                "MATCH (n) WHERE (n:SyncGuide OR n:SyncTopic) "
                "AND n.slug STARTS WITH $prefix DETACH DELETE n",
                prefix=prefix,
            )


def test_async_path_retains_models_and_stream_closes_on_early_exit(url: str) -> None:
    run(check_async_path_and_stream(url))


async def check_async_path_and_stream(url: str) -> None:
    prefix = uuid4().hex
    source_slug, peer_slug, weak_slug = (
        f"{prefix}-{suffix}" for suffix in ("s", "p", "w")
    )

    async with aio.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            async with db.transaction:
                topic = await AsyncTopic(slug=prefix).save()
                source = await AsyncGuide(slug=source_slug).save()
                peer = await AsyncGuide(slug=peer_slug).save()
                weak = await AsyncGuide(slug=weak_slug).save()
                await source.topics.connect(topic, {"weight": 0.9})
                await peer.topics.connect(topic, {"weight": 0.8})
                await weak.topics.connect(topic, {"weight": 0.2})

            result = await driver.execute_query(
                PATHS,
                source=source_slug,
                prefix=prefix,
                edge="PAPILIO_ASYNC_ABOUT",
                min_weight=0.8,
            )
            (record,) = result.records
            native_path: object = record["path"]
            assert isinstance(native_path, NativePath)
            path = aio.Path(native_path)
            assert record["slug"] == peer_slug and record["hops"] == len(path) == 2
            assert [type(node) for node in path.nodes] == [
                AsyncGuide,
                AsyncTopic,
                AsyncGuide,
            ]
            assert path.start_node == source and path.end_node == peer
            first, second = path.relationships
            assert isinstance(first, AsyncAbout) and first.weight == 0.9
            assert isinstance(second, AsyncAbout) and second.weight == 0.8

            guides = AsyncGuide.nodes.filter(slug__startswith=prefix).order_by("slug")
            assert [guide.slug async for guide in guides] == [
                peer_slug,
                source_slug,
                weak_slug,
            ]

            # Neo4j 6.1 does not annotate its native session configuration.
            async with driver.session(fetch_size=2) as session:  # pyright: ignore[reportUnknownMemberType]
                stream = await session.run(ROWS, count=20)
                rows = aiter(stream)
                values = [(await anext(rows))["number"] for _ in range(3)]
                assert values == [1, 2, 3]
            with pytest.raises(ResultConsumedError):
                await anext(rows)
            probe = await driver.execute_query("RETURN 1 AS ok")
            assert probe.records[0]["ok"] == 1
        finally:
            await driver.execute_query(
                "MATCH (n) WHERE (n:AsyncGuide OR n:AsyncTopic) "
                "AND n.slug STARTS WITH $prefix DETACH DELETE n",
                prefix=prefix,
            )
