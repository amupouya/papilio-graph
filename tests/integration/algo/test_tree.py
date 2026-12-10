from importlib.util import find_spec
from typing import assert_type

import pytest

if find_spec("_papilio_graph_algo") is None:
    pytest.skip(
        "Install the native algo wheel for this suite.", allow_module_level=True
    )
else:
    from papilio_graph.algo import tree


def test_rooted_queries_share_prepared_tree_state() -> None:
    hierarchy = tree.from_edges(
        [("docs", "api"), ("docs", "guide"), ("api", "auth"), ("api", "errors")],
        root="docs",
    )
    assert_type(hierarchy, tree.Tree[str])
    assert hierarchy.root == "docs"
    assert hierarchy.parent("docs") is None
    assert hierarchy.parent("auth") == "api"
    assert hierarchy.children("docs") == ("api", "guide")
    assert hierarchy.ancestors("auth") == ("api", "docs")
    assert hierarchy.subtree("api") == ("api", "auth", "errors")
    assert hierarchy.preorder() == ("docs", "api", "auth", "errors", "guide")
    assert hierarchy.leaves() == ("auth", "errors", "guide")
    assert hierarchy.depth("errors") == hierarchy.height() == 2
    assert hierarchy.is_ancestor("api", "auth")
    assert hierarchy.is_ancestor("api", "api")
    assert not hierarchy.is_ancestor("guide", "auth")
    assert hierarchy.lca("auth", "errors") == "api"
    assert hierarchy.lca("guide", "auth") == "docs"
    assert hierarchy.path("errors", "guide") == ("errors", "api", "docs", "guide")
    assert hierarchy.distance("errors", "guide") == 3


def test_tree_rejects_multiple_parents_cycles_and_unknown_nodes() -> None:
    with pytest.raises(ValueError, match="one parent"):
        tree.from_edges([(0, 2), (0, 1), (1, 2)], root=0)
    with pytest.raises(ValueError, match="reachable"):
        tree.from_edges([(1, 2), (2, 1)], root=0)

    one = tree.from_edges([], root=0)
    assert one.lca(0, 0) == 0
    assert one.path(0, 0) == (0,)
    with pytest.raises(KeyError):
        one.children(1)


def test_deep_tree_uses_no_python_or_rust_recursion() -> None:
    count = 10_000
    chain = tree.from_edges(((i - 1, i) for i in range(1, count)), root=0)
    assert chain.height() == count - 1
    assert chain.lca(count // 2, count - 1) == count // 2
    assert chain.subtree(count - 3) == (count - 3, count - 2, count - 1)


def test_tree_diameter_and_unordered_rooted_shape() -> None:
    hierarchy = tree.from_edges(
        [("a", "b"), ("a", "c"), ("b", "d"), ("d", "e")], root="a"
    )
    relabeled = tree.from_edges([(0, 9), (0, 1), (1, 2), (2, 3)], root=0)
    distinct = tree.from_edges([(0, 1), (0, 2), (1, 3), (2, 4)], root=0)
    assert hierarchy.postorder() == ("e", "d", "b", "c", "a")
    assert hierarchy.diameter() == ("e", "d", "b", "a", "c")
    assert hierarchy.is_isomorphic(relabeled)
    assert not hierarchy.is_isomorphic(distinct)
