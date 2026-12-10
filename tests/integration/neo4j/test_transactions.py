from asyncio import CancelledError, Event, create_task, run, wait_for
from typing import assert_type
from uuid import uuid4

import pytest
from neo4j.exceptions import ClientError

from papilio_graph.neo4j import aio, sync

from .guides import AsyncGuide, SyncGuide


@sync.tx.write
def create_guide(slug: str, *, fail: RuntimeError | None = None) -> str:
    guide = SyncGuide(slug=slug).save()
    if fail is not None:
        raise fail
    return guide.slug


@sync.tx.read
def find_guide(slug: str) -> SyncGuide | None:
    return SyncGuide.nodes.get_or_none(slug=slug)


@sync.tx.read
def write_in_read_transaction(slug: str) -> None:
    SyncGuide(slug=slug).save()


def test_sync_decorators_commit_rollback_and_use_read_access(url: str) -> None:
    prefix = uuid4().hex
    saved, rolled_back, read_only = (f"{prefix}-{suffix}" for suffix in ("s", "r", "o"))

    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            assert assert_type(create_guide(saved), str) == saved
            guide = assert_type(find_guide(saved), SyncGuide | None)
            assert guide is not None and guide.slug == saved

            failure = RuntimeError("write failed")
            with pytest.raises(RuntimeError, match="write failed") as caught:
                create_guide(rolled_back, fail=failure)
            assert caught.value is failure
            assert find_guide(rolled_back) is None

            with pytest.raises(ClientError) as forbidden:
                write_in_read_transaction(read_only)
            assert forbidden.value.code == "Neo.ClientError.Statement.AccessMode"
            assert find_guide(read_only) is None
        finally:
            driver.execute_query(
                "MATCH (n:SyncGuide) WHERE n.slug STARTS WITH $prefix DETACH DELETE n",
                prefix=prefix,
            )


@aio.tx.write
async def create_guide_async(slug: str, *, fail: RuntimeError | None = None) -> str:
    guide = await AsyncGuide(slug=slug).save()
    if fail is not None:
        raise fail
    return guide.slug


@aio.tx.read
async def find_guide_async(slug: str) -> AsyncGuide | None:
    return await AsyncGuide.nodes.get_or_none(slug=slug)


@aio.tx.write
async def pause_after_write(slug: str, *, written: Event, resume: Event) -> None:
    await AsyncGuide(slug=slug).save()
    written.set()
    await resume.wait()


def test_async_decorators_commit_and_rollback_on_error_or_cancellation(
    url: str,
) -> None:
    run(check_async_transactions(url))


async def check_async_transactions(url: str) -> None:
    prefix = uuid4().hex
    saved, rolled_back, cancelled = (f"{prefix}-{suffix}" for suffix in ("s", "r", "c"))

    async with aio.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            assert assert_type(await create_guide_async(saved), str) == saved
            guide = assert_type(await find_guide_async(saved), AsyncGuide | None)
            assert guide is not None and guide.slug == saved

            failure = RuntimeError("write failed")
            with pytest.raises(RuntimeError, match="write failed") as caught:
                await create_guide_async(rolled_back, fail=failure)
            assert caught.value is failure
            assert await find_guide_async(rolled_back) is None

            written, resume = Event(), Event()
            task = create_task(
                pause_after_write(cancelled, written=written, resume=resume)
            )
            try:
                await wait_for(written.wait(), timeout=10)
            finally:
                task.cancel()
                with pytest.raises(CancelledError):
                    await task
            assert await find_guide_async(cancelled) is None
        finally:
            await driver.execute_query(
                "MATCH (n:AsyncGuide) WHERE n.slug STARTS WITH $prefix DETACH DELETE n",
                prefix=prefix,
            )
