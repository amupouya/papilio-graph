from datetime import datetime, timezone
from uuid import uuid4

import pytest
from neo4j.spatial import WGS84Point
from neo4j.time import DateTime as StoredDateTime

from papilio_graph.neo4j import sync


class Visit(sync.Node):
    slug = sync.prop.Str(required=True)
    formatted = sync.prop.DateTimeFormat(format="%Y-%m-%d %H:%M %z", required=True)
    native = sync.prop.DateTimeNeo4j(required=True)


def test_temporal_properties_keep_distinct_native_storage(url: str) -> None:
    slug = uuid4().hex
    stamp = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            visit = Visit(slug=slug)
            visit.formatted = stamp
            visit.native = stamp
            visit.save()
            result = driver.execute_query(
                "MATCH (v:Visit {slug: $slug}) "
                "RETURN v.formatted AS text, v.native AS dt",
                slug=slug,
            )
            (record,) = result.records
            assert record["text"] == "2026-12-10 09:00 +0000"
            assert isinstance(record["dt"], StoredDateTime)
            restored = Visit.nodes.get(slug=slug)
            assert restored.formatted == restored.native == stamp
        finally:
            driver.execute_query("MATCH (v:Visit {slug: $slug}) DELETE v", slug=slug)


def test_spatial_property_stores_a_native_neo4j_point(url: str) -> None:
    pytest.importorskip("shapely")
    from papilio_graph.neo4j import geo

    class Waypoint(sync.Node):
        slug = sync.prop.Str(required=True)
        point = geo.Point(crs="wgs-84", required=True)

    slug = uuid4().hex
    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            point = geo.PointValue(longitude=51.4, latitude=35.7)
            Waypoint(slug=slug, point=point).save()
            result = driver.execute_query(
                "MATCH (n:Waypoint {slug: $slug}) RETURN n.point AS point", slug=slug
            )
            raw: object = result.records[0]["point"]
            assert isinstance(raw, WGS84Point)
            assert raw.srid == 4326 and raw.longitude == 51.4 and raw.latitude == 35.7
        finally:
            driver.execute_query("MATCH (n:Waypoint {slug: $slug}) DELETE n", slug=slug)
