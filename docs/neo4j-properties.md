# Neo4j properties

Both `papilio_graph.neo4j.sync` and `papilio_graph.neo4j.aio` share `prop`.
These are Neomodel's native properties, with the same options and storage
formats. They do not open a database connection.

| Area | Properties |
| --- | --- |
| Scalars | `Str`, `Bool`, `Int`, `Float` |
| Text | `Normalized`, `Regex`, `Email` |
| Identity and aliases | `Uid`, `Alias` |
| Collections | `Array` for a native list, `Json` for a value stored as JSON text |
| Date and time | `Date`, `DateTime`, `DateTimeFormat`, `DateTimeNeo4j` |
| Extension | `Property` for a custom native property |
| Index declarations | `FulltextIndex`, `VectorIndex` |

`Date` uses an ISO date string. `DateTime` uses epoch seconds and
`DateTimeFormat` uses an explicitly formatted string. Both return Python
`datetime` values. Choose `DateTimeNeo4j` when Cypher must treat the stored
value as a native temporal value rather than a number or string.

```python
from papilio_graph.neo4j.aio import Node, prop


class Visit(Node):
    recorded_at = prop.DateTimeNeo4j(required=True)
    entered_at = prop.DateTimeFormat(format="%Y-%m-%d %H:%M %z")
    labels = prop.Array(prop.Str())
```

For native points, install `python -m pip install '.[neo4j-spatial]'` from
this checkout. `geo.Point` declares what coordinate system the field expects.
`geo.PointValue` builds the corresponding Neomodel value. The ordinary
`neo4j` extra does not require Shapely.

```python
from papilio_graph.neo4j import geo
from papilio_graph.neo4j.sync import Node


class Waypoint(Node):
    location = geo.Point(crs="wgs-84", required=True)


tehran = Waypoint(location=geo.PointValue(longitude=51.4, latitude=35.7))
```

Run the [Neo4j quickstart](neo4j.md) before calling `tehran.save()` inside
a synchronous connection scope. Neo4j stores `location` as a native point
for spatial queries.
