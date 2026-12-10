from papilio_graph.neo4j import aio, sync


class SyncTopic(sync.Node):
    slug = sync.prop.Str(required=True)


class AsyncTopic(aio.Node):
    slug = aio.prop.Str(required=True)
