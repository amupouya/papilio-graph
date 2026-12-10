try:
    from _papilio_graph_algo import CoreGraph as CoreGraph
    from _papilio_graph_algo import CoreTree as CoreTree
except ModuleNotFoundError as error:
    if error.name != "_papilio_graph_algo":
        raise
    raise ImportError(
        "Install 'papilio-graph[algo]' to use graph algorithms."
    ) from error
