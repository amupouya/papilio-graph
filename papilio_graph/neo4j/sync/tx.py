"""Typed transaction decorators for synchronous Neo4j services."""

from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from neomodel import db

__all__ = ["read", "write"]

_P = ParamSpec("_P")
_R = TypeVar("_R")


def read(func: Callable[_P, _R]) -> Callable[_P, _R]:
    """Run a synchronous function in a native Neo4j read transaction."""

    @wraps(func)
    def wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        with db.read_transaction:
            return func(*args, **kwargs)

    return wrapped


def write(func: Callable[_P, _R]) -> Callable[_P, _R]:
    """Run a synchronous function in a native Neo4j write transaction."""

    @wraps(func)
    def wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        with db.write_transaction:
            return func(*args, **kwargs)

    return wrapped
