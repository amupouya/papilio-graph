"""Neo4j graph models and native queries."""

from importlib.util import find_spec

if find_spec("neomodel") is None:
    raise ImportError("Install 'papilio-graph[neo4j]' to use Neo4j models.")
