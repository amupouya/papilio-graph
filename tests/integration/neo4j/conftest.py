from os import getenv

import pytest


@pytest.fixture
def url() -> str:
    value = getenv("PAPILIO_TEST_NEO4J_URL")
    if not value:
        pytest.skip("Set PAPILIO_TEST_NEO4J_URL to a disposable database.")
    return value
