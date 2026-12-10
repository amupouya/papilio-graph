from neomodel import AsyncStructuredNode, adb

from .._internal.schema import CONSTRAINTS, INDEXES, Change, Rule, review, rules

__all__ = ["Change", "Rule", "plan"]


async def plan(*models: type[AsyncStructuredNode]) -> tuple[Change, ...]:
    """Compare selected models with Neo4j without changing the database."""
    expected = rules(models)
    if not expected:
        return ()
    indexes, _ = await adb.cypher_query(INDEXES)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    constraints, _ = await adb.cypher_query(CONSTRAINTS)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    return review(expected, indexes + constraints)  # pyright: ignore[reportUnknownArgumentType]
