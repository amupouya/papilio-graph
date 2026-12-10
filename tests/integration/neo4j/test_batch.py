from asyncio import run
from collections.abc import AsyncIterator
from typing import assert_type
from uuid import uuid4

import pytest
from neomodel import ConstraintValidationFailed

from papilio_graph.neo4j import aio, sync


class SyncImportTopic(sync.Node):
    slug = sync.prop.Str(required=True, unique_index=True)


class SyncImportAbout(sync.Rel):
    uid = sync.prop.Str(required=True, unique_index=True, db_property="link_id")
    weight = sync.prop.Float(required=True)


class SyncImportGuide(sync.Node):
    slug = sync.prop.Str(required=True, unique_index=True, db_property="guide_slug")
    topics = sync.rel.To(SyncImportTopic, "PAPILIO_SYNC_IMPORT", model=SyncImportAbout)


class AsyncImportTopic(aio.Node):
    slug = aio.prop.Str(required=True, unique_index=True)


class AsyncImportAbout(aio.Rel):
    uid = aio.prop.Str(required=True, unique_index=True)
    weight = aio.prop.Float(required=True)


class AsyncImportGuide(aio.Node):
    slug = aio.prop.Str(required=True, unique_index=True)
    topics = aio.rel.To(
        AsyncImportTopic, "PAPILIO_ASYNC_IMPORT", model=AsyncImportAbout
    )


def test_sync_batch_preserves_edge_identity(url: str) -> None:
    prefix = uuid4().hex
    guide_slug, topic_slug, alternative_slug = (f"{prefix}-{i}" for i in range(3))
    importer = sync.batch.Edges(
        SyncImportGuide.topics,
        source=SyncImportGuide.slug,
        target=SyncImportTopic.slug,
        key=SyncImportAbout.uid,
    )
    assert importer.merge(()) == sync.batch.Report(0, 0)
    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            db.install_labels(SyncImportGuide)
            db.install_labels(SyncImportTopic)
            guide = SyncImportGuide(slug=guide_slug).save()
            topic = SyncImportTopic(slug=topic_slug).save()
            SyncImportTopic(slug=alternative_slug).save()
            rows = (
                sync.batch.Edge(
                    guide_slug,
                    topic_slug,
                    SyncImportAbout(uid=f"{prefix}-{i}", weight=float(i)),
                )
                for i in range(3)
            )
            assert assert_type(
                importer.merge(rows, batch_size=2), sync.batch.Report
            ) == (sync.batch.Report(3, 2))
            edge_data = SyncImportAbout(uid=f"{prefix}-1", weight=9.0)
            importer.merge([sync.batch.Edge(guide_slug, topic_slug, edge_data)])
            edges = guide.topics.all_relationships(topic)
            assert {edge.uid: edge.weight for edge in edges} == {
                f"{prefix}-0": 0.0,
                f"{prefix}-1": 9.0,
                f"{prefix}-2": 2.0,
            }
            with pytest.raises(ConstraintValidationFailed):
                importer.merge(
                    [sync.batch.Edge(guide_slug, alternative_slug, edge_data)]
                )
        finally:
            driver.execute_query(
                "MATCH (n) WHERE "
                "(n:SyncImportGuide AND n.guide_slug STARTS WITH $prefix) "
                "OR (n:SyncImportTopic AND n.slug STARTS WITH $prefix) DETACH DELETE n",
                prefix=prefix,
            )


def test_async_batch_rolls_back_only_the_failed_batch(url: str) -> None:
    run(check_async_batch(url))


async def check_async_batch(url: str) -> None:
    prefix = uuid4().hex
    guide_slug, topic_slug, missing_slug = (f"{prefix}-{i}" for i in range(3))
    importer = aio.batch.Edges(
        AsyncImportGuide.topics,
        source=AsyncImportGuide.slug,
        target=AsyncImportTopic.slug,
        key=AsyncImportAbout.uid,
    )

    async def input_rows() -> AsyncIterator[aio.batch.Edge[str, str, AsyncImportAbout]]:
        for i in range(4):
            data = AsyncImportAbout(uid=f"{prefix}-{i}", weight=float(i))
            target = missing_slug if i == 3 else topic_slug
            yield aio.batch.Edge(guide_slug, target, data)
        pytest.fail("The importer must not consume input beyond the failed batch.")

    async with aio.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            await db.install_labels(AsyncImportGuide)
            await db.install_labels(AsyncImportTopic)
            guide = await AsyncImportGuide(slug=guide_slug).save()
            topic = await AsyncImportTopic(slug=topic_slug).save()
            with pytest.raises(aio.batch.MissingEndpoints) as failed:
                await importer.merge(input_rows(), batch_size=2)
            assert failed.value.report == aio.batch.Report(written=2, batches=1)
            assert failed.value.rows == (
                aio.batch.MissingEndpoint(
                    4, f"{prefix}-3", guide_slug, missing_slug, False, True
                ),
            )
            edges = await guide.topics.all_relationships(topic)
            assert {edge.uid for edge in edges} == {f"{prefix}-0", f"{prefix}-1"}
        finally:
            await driver.execute_query(
                "MATCH (n) WHERE (n:AsyncImportGuide OR n:AsyncImportTopic) "
                "AND n.slug STARTS WITH $prefix DETACH DELETE n",
                prefix=prefix,
            )
