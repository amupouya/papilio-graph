from collections.abc import Generator
from contextlib import contextmanager

from neomodel import db
from neomodel.sync_.database import Database


@contextmanager
def connect(url: str) -> Generator[Database]:
    """Own the process-wide sync Neomodel connection for one application lifetime."""
    existing = db.driver
    if existing is not None:
        raise RuntimeError("A sync Neomodel connection is already configured.")

    try:
        db.set_connection(url=url)
        if db.database_version is None:
            # Neomodel's server-version probe suppresses ServiceUnavailable.
            driver = db.driver
            assert driver is not None
            driver.verify_connectivity()  # pyright: ignore[reportUnknownMemberType]
        yield db
    finally:
        db.close_connection()
