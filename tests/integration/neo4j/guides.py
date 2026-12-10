from papilio_graph.neo4j import aio, sync

from .topics import AsyncTopic, SyncTopic


class SyncAbout(sync.Rel):
    weight = sync.prop.Float(required=True)


class SyncGuide(sync.Node):
    slug = sync.prop.Str(required=True)
    topics = sync.rel.To(SyncTopic, "PAPILIO_SYNC_ABOUT", model=SyncAbout)


class AsyncAbout(aio.Rel):
    weight = aio.prop.Float(required=True)


class AsyncGuide(aio.Node):
    slug = aio.prop.Str(required=True)
    topics = aio.rel.To(AsyncTopic, "PAPILIO_ASYNC_ABOUT", model=AsyncAbout)
