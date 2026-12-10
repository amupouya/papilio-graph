from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from neomodel import adb
from neomodel.async_.database import AsyncDatabase


@asynccontextmanager
async def connect(url: str) -> AsyncGenerator[AsyncDatabase]:
    """Own the process-wide async Neomodel connection for one application lifetime."""
    existing = adb.driver
    if existing is not None:
        raise RuntimeError("An async Neomodel connection is already configured.")

    try:
        await adb.set_connection(url=url)
        if await adb.database_version is None:
            # Neomodel's server-version probe suppresses ServiceUnavailable.
            driver = adb.driver
            assert driver is not None
            await driver.verify_connectivity()  # pyright: ignore[reportUnknownMemberType]
        yield adb
    finally:
        await adb.close_connection()
