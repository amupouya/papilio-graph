from importlib.resources import files

_SOURCES = files("papilio_graph.neo4j._internal._cypher")


def load_query(filename: str) -> str:
    return _SOURCES.joinpath(filename).read_text(encoding="utf-8")
