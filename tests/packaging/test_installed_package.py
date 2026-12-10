from importlib.metadata import distribution
from importlib.resources import files

from packaging.requirements import Requirement


def test_base_package_is_typed_and_independent() -> None:
    package = distribution("papilio-graph")
    assert package.metadata["Requires-Python"] == ">=3.11"
    assert package.metadata["License-Expression"] == "MIT"
    expected = {
        "algo": {("papilio-graph-algo", ())},
        "neo4j": {("neomodel", ())},
        "neo4j-dishka": {("neomodel", ()), ("dishka", ())},
        "neo4j-spatial": {("neomodel", ("shapely",))},
    }
    assert set(package.metadata.get_all("Provides-Extra", [])) == set(expected)
    requirements = [Requirement(rule) for rule in package.requires or ()]
    for requirement in requirements:
        assert requirement.marker is not None
        assert not requirement.marker.evaluate({"extra": ""})
    for extra, wanted in expected.items():
        enabled = {
            (rule.name, tuple(sorted(rule.extras)))
            for rule in requirements
            if rule.marker is not None and rule.marker.evaluate({"extra": extra})
        }
        assert enabled == wanted
    assert files("papilio_graph").joinpath("py.typed").is_file()


def test_wheel_includes_neo4j_query_resources() -> None:
    sources = files("papilio_graph").joinpath("neo4j", "_internal", "_cypher")
    for filename in (
        "constraints.cypher",
        "edge_constraints.cypher",
        "indexes.cypher",
        "merge_edges.cypher",
    ):
        assert sources.joinpath(filename).is_file()
