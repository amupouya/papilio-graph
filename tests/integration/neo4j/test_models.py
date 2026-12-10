from asyncio import run
from typing import assert_type
from uuid import uuid4

import pytest

from papilio_graph.neo4j import aio, sync

from .guides import AsyncAbout, AsyncGuide, SyncAbout, SyncGuide
from .topics import AsyncTopic, SyncTopic


def test_sync_graph_relations_and_rollback(url: str) -> None:
    slug = uuid4().hex
    rollback_slug = f"{slug}-rollback"

    with sync.connect(url) as db:
        native_driver = db.driver
        assert native_driver is not None
        try:
            with (
                pytest.raises(RuntimeError, match="already configured"),
                sync.connect(url),
            ):
                pytest.fail("A nested context must not replace the active connection.")
            assert db.driver is native_driver

            with db.transaction:
                guide = SyncGuide(slug=slug).save()
                topic = SyncTopic(slug=slug).save()
                edge = guide.topics.connect(topic, {"weight": 0.3})
            with pytest.raises(ValueError, match="Expected node of class SyncTopic"):
                guide.topics.connect(guide)  # pyright: ignore[reportArgumentType]
            assert isinstance(edge, SyncAbout)
            assert guide.topics.match(weight__gte=0.8).all() == []

            edge.weight = 0.9
            edge.save()
            matches = guide.topics.match(weight__gte=0.8).all()
            assert_type(matches, list[SyncTopic])
            assert [item.slug for item in matches] == [slug]
            assert len(guide.topics.all_relationships(topic)) == 1

            with pytest.raises(ValueError, match="element id"), db.transaction:
                pending = SyncGuide(slug=rollback_slug).save()
                unsaved = SyncTopic(slug=rollback_slug)
                pending.topics.connect(unsaved, {"weight": 1.0})
            assert SyncGuide.nodes.get_or_none(slug=rollback_slug) is None
        finally:
            native_driver.execute_query(
                "MATCH (n) WHERE (n:SyncGuide OR n:SyncTopic) "
                "AND n.slug IN $slugs DETACH DELETE n",
                slugs=[slug, rollback_slug],
            )

    assert sync.db.driver is None


def test_async_graph_relations_and_rollback(url: str) -> None:
    run(check_async_graph(url))


async def check_async_graph(url: str) -> None:
    slug = uuid4().hex
    rollback_slug = f"{slug}-rollback"

    async with aio.connect(url) as db:
        native_driver = db.driver
        assert native_driver is not None
        try:
            async with db.transaction:
                guide = await AsyncGuide(slug=slug).save()
                topic = await AsyncTopic(slug=slug).save()
                edge = await guide.topics.connect(topic, {"weight": 0.3})
            with pytest.raises(ValueError, match="Expected node of class AsyncTopic"):
                await guide.topics.connect(guide)  # pyright: ignore[reportArgumentType]
            assert isinstance(edge, AsyncAbout)
            assert await guide.topics.match(weight__gte=0.8).all() == []

            edge.weight = 0.9
            await edge.save()
            matches = await guide.topics.match(weight__gte=0.8).all()
            assert_type(matches, list[AsyncTopic])
            assert [item.slug for item in matches] == [slug]
            assert len(await guide.topics.all_relationships(topic)) == 1

            with pytest.raises(ValueError, match="element id"):
                async with db.transaction:
                    pending = await AsyncGuide(slug=rollback_slug).save()
                    unsaved = AsyncTopic(slug=rollback_slug)
                    await pending.topics.connect(unsaved, {"weight": 1.0})
            assert await AsyncGuide.nodes.get_or_none(slug=rollback_slug) is None
        finally:
            await native_driver.execute_query(
                "MATCH (n) WHERE (n:AsyncGuide OR n:AsyncTopic) "
                "AND n.slug IN $slugs DETACH DELETE n",
                slugs=[slug, rollback_slug],
            )

    assert aio.db.driver is None
