from asyncio import run

from papilio_graph.neo4j import aio, sync


class SchemaTopic(sync.Node):
    slug = sync.prop.Str(required=True, unique_index=True)


class SchemaAbout(sync.Rel):
    uid = sync.prop.Str(required=True, unique_index=True)


class SchemaGuide(sync.Node):
    slug = sync.prop.Str(required=True, unique_index=True, db_property="guide_slug")
    title = sync.prop.Str(required=True, unique_index=True)
    topics = sync.rel.To(SchemaTopic, "SCHEMA_ABOUT", model=SchemaAbout)


class SchemaDocument(aio.Node):
    slug = aio.prop.Str(index=True)
    text = aio.prop.Str(fulltext_index=aio.prop.FulltextIndex())
    embedding = aio.prop.Array(
        aio.prop.Float(), vector_index=aio.prop.VectorIndex(dimensions=4)
    )


def test_sync_schema_matches_native_identity_and_checks_unique_conflicts(
    url: str,
) -> None:
    assert sync.schema.plan() == ()
    with sync.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            driver.execute_query(
                "CREATE CONSTRAINT schema_guide_custom IF NOT EXISTS "
                "FOR (n:SchemaGuide) REQUIRE n.guide_slug IS UNIQUE"
            )
            driver.execute_query(
                "CREATE INDEX schema_guide_title_range IF NOT EXISTS "
                "FOR (n:SchemaGuide) ON (n.title)"
            )
            driver.execute_query(
                "CREATE CONSTRAINT schema_about_custom IF NOT EXISTS "
                "FOR ()-[r:SCHEMA_ABOUT]-() REQUIRE r.uid IS UNIQUE"
            )

            changes = sync.schema.plan(SchemaGuide, SchemaTopic, SchemaGuide)
            entries = {
                (entry.rule.label, entry.rule.property): entry for entry in changes
            }
            assert len(entries) == len(changes) == 4
            altered = entries["SchemaGuide", "guide_slug"]
            assert (altered.status, altered.existing_name) == (
                "unchanged",
                "schema_guide_custom",
            )
            edge = entries["SCHEMA_ABOUT", "uid"]
            assert edge.status == "unchanged" and edge.rule.entity == "RELATIONSHIP"
            assert entries["SchemaGuide", "title"].status == "conflict"
            assert entries["SchemaTopic", "slug"].status == "missing"
            assert sync.schema.plan(SchemaGuide, SchemaTopic) == changes

            db.install_labels(SchemaTopic)
            (installed,) = sync.schema.plan(SchemaTopic)
            assert installed.status == "unchanged"
        finally:
            driver.execute_query("DROP CONSTRAINT schema_guide_custom IF EXISTS")
            driver.execute_query("DROP INDEX schema_guide_title_range IF EXISTS")
            driver.execute_query("DROP CONSTRAINT schema_about_custom IF EXISTS")
            driver.execute_query(
                "DROP CONSTRAINT constraint_unique_SchemaTopic_slug IF EXISTS"
            )


def test_async_schema_compares_fulltext_vector_and_name_conflicts(url: str) -> None:
    run(check_async_schema(url))


async def check_async_schema(url: str) -> None:
    async with aio.connect(url) as db:
        driver = db.driver
        assert driver is not None
        try:
            await driver.execute_query(
                "CREATE FULLTEXT INDEX schema_document_text IF NOT EXISTS "
                "FOR (n:SchemaDocument) ON EACH [n.text]"
            )
            await driver.execute_query(
                "CREATE VECTOR INDEX schema_document_vector IF NOT EXISTS "
                "FOR (n:SchemaDocument) ON (n.embedding) OPTIONS "
                "{indexConfig: {`vector.dimensions`: 3, "
                "`vector.similarity_function`: 'cosine'}}"
            )
            await driver.execute_query(
                "CREATE INDEX index_SchemaDocument_slug IF NOT EXISTS "
                "FOR (n:DifferentSchemaDocument) ON (n.slug)"
            )
            await driver.execute_query("CALL db.awaitIndexes(30)")
            changes = await aio.schema.plan(SchemaDocument)
            entries = {entry.rule.kind: entry for entry in changes}
            assert entries["FULLTEXT"].status == "unchanged"
            assert entries["FULLTEXT"].state == "ONLINE"
            vector = entries["VECTOR"]
            assert vector.status == "conflict"
            assert vector.differences == ("vector.dimensions: expected 4, found 3",)
            index = entries["RANGE"]
            assert index.status == "conflict" and index.differences == (
                "name already in use by RANGE on DifferentSchemaDocument (slug)",
            )
        finally:
            await driver.execute_query("DROP INDEX schema_document_text IF EXISTS")
            await driver.execute_query("DROP INDEX schema_document_vector IF EXISTS")
            await driver.execute_query("DROP INDEX index_SchemaDocument_slug IF EXISTS")
