"""Native Neo4j point properties, with the optional spatial extra."""

from importlib.util import find_spec

if find_spec("shapely") is None:
    raise ImportError("Install 'papilio-graph[neo4j-spatial]' to use point properties.")
else:
    from neomodel.contrib.spatial_properties import NeomodelPoint as PointValue
    from neomodel.contrib.spatial_properties import PointProperty as Point

__all__ = ["Point", "PointValue"]
