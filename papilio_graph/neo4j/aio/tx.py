"""Typed transaction decorators for async Neo4j services."""

from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import ParamSpec, TypeVar

from neomodel import adb

__all__ = ["read", "write"]

_P = ParamSpec("_P")
_R = TypeVar("_R")


def read(func: Callable[_P, Awaitable[_R]]) -> Callable[_P, Coroutine[None, None, _R]]:
    """Run an async function in a native Neo4j read transaction."""

    @wraps(func)
    async def wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        async with adb.read_transaction:
            return await func(*args, **kwargs)

    return wrapped


def write(func: Callable[_P, Awaitable[_R]]) -> Callable[_P, Coroutine[None, None, _R]]:
    """Run an async function in a native Neo4j write transaction."""

    @wraps(func)
    async def wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        async with adb.write_transaction:
            return await func(*args, **kwargs)

    return wrapped
