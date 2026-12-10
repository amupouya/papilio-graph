mod analysis;
mod euler;
mod flow;
mod graph;
mod input;
mod routes;
mod tree;
mod walks;

use pyo3::exceptions::{PyIndexError, PyOverflowError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;

use crate::flow::Flow;
use crate::graph::{Graph, Result};
use crate::routes::{Method, Route};
use crate::tree::Tree;
use crate::walks::{WalkMethod, COUNT_OVERFLOW};

fn checked<T>(result: Result<T>) -> PyResult<T> {
    result.map_err(|error| {
        if error == COUNT_OVERFLOW {
            PyOverflowError::new_err(error)
        } else {
            PyValueError::new_err(error)
        }
    })
}

#[pyclass(frozen, module = "_papilio_graph_algo._core")]
struct CoreGraph(Graph);

#[pymethods]
impl CoreGraph {
    #[staticmethod]
    fn from_edges<'py>(
        py: Python<'py>,
        edges: &Bound<'py, PyAny>,
        nodes: &Bound<'py, PyAny>,
        directed: bool,
        dense: Option<usize>,
    ) -> PyResult<(Self, Bound<'py, PyDict>)> {
        let (labels, edges) = input::graph_input(py, edges, nodes, dense)?;
        let size = labels.len();
        let core = checked(py.detach(move || Graph::new(size, edges, directed)))?;
        Ok((Self(core), labels))
    }

    fn edge(&self, id: isize) -> PyResult<(usize, usize, f64)> {
        let edge = usize::try_from(id)
            .ok()
            .and_then(|id| self.0.edges.get(id))
            .ok_or_else(|| PyIndexError::new_err("Edge index is outside the graph."))?;
        Ok((edge.source, edge.target, edge.weight))
    }

    fn edge_count(&self) -> usize {
        self.0.edges.len()
    }

    fn neighbors(&self, node: usize) -> PyResult<Vec<usize>> {
        checked(self.0.neighbors(node))
    }

    fn bfs(&self, py: Python<'_>, node: usize) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.bfs(node)))
    }

    fn dfs(&self, py: Python<'_>, node: usize) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.dfs(node)))
    }

    fn components(&self, py: Python<'_>, strong: bool) -> Vec<Vec<usize>> {
        py.detach(|| self.0.components(strong))
    }

    fn topological(&self, py: Python<'_>) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.topological()))
    }

    fn minimum_spanning_forest(&self, py: Python<'_>) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.forest()))
    }

    fn cuts(&self, py: Python<'_>) -> PyResult<(Vec<usize>, Vec<usize>)> {
        checked(py.detach(|| self.0.cuts()))
    }

    fn pagerank(
        &self,
        py: Python<'_>,
        damping: f64,
        tolerance: f64,
        steps: usize,
    ) -> PyResult<Vec<f64>> {
        checked(py.detach(|| self.0.pagerank(damping, tolerance, steps)))
    }

    fn max_flow(&self, py: Python<'_>, source: usize, sink: usize) -> PyResult<Flow> {
        checked(py.detach(|| self.0.max_flow(source, sink)))
    }

    fn bipartite_matching(
        &self,
        py: Python<'_>,
        left: Vec<usize>,
    ) -> PyResult<Vec<(usize, usize)>> {
        checked(py.detach(move || self.0.bipartite_matching(left)))
    }

    fn walk_count(
        &self,
        py: Python<'_>,
        source: usize,
        target: usize,
        steps: u64,
        modulus: Option<u64>,
        method: &str,
    ) -> PyResult<u128> {
        let method = checked(WalkMethod::parse(method))?;
        checked(py.detach(|| self.0.walk_count(source, target, steps, modulus, method)))
    }

    fn shortest_walk(
        &self,
        py: Python<'_>,
        source: usize,
        target: usize,
        steps: u64,
        method: &str,
    ) -> PyResult<Option<f64>> {
        let method = checked(WalkMethod::parse(method))?;
        checked(py.detach(|| self.0.shortest_walk(source, target, steps, method)))
    }

    fn eulerian_walk(&self, py: Python<'_>, start: usize) -> PyResult<Option<Route>> {
        checked(py.detach(|| self.0.eulerian_walk(start)))
    }

    fn route(
        &self,
        py: Python<'_>,
        start: usize,
        target: usize,
        method: &str,
    ) -> PyResult<Option<Route>> {
        let method = checked(Method::parse(method))?;
        checked(py.detach(|| self.0.route(start, target, method)))
    }

    fn distances(&self, py: Python<'_>, start: usize, method: &str) -> PyResult<Vec<(usize, f64)>> {
        let method = checked(Method::parse(method))?;
        checked(py.detach(|| self.0.distances(start, method)))
    }
}

#[pyclass(frozen, module = "_papilio_graph_algo._core")]
struct CoreTree(Tree);

#[pymethods]
impl CoreTree {
    #[new]
    fn new(
        py: Python<'_>,
        count: usize,
        root: usize,
        edges: Vec<(usize, usize)>,
    ) -> PyResult<Self> {
        checked(py.detach(move || Tree::new(count, root, edges))).map(Self)
    }

    fn parent(&self, node: usize) -> PyResult<Option<usize>> {
        checked(self.0.parent(node))
    }

    fn children(&self, node: usize) -> PyResult<Vec<usize>> {
        checked(self.0.children(node))
    }

    fn depth(&self, node: usize) -> PyResult<usize> {
        checked(self.0.depth(node))
    }

    fn height(&self, py: Python<'_>) -> usize {
        py.detach(|| self.0.height())
    }

    fn subtree(&self, node: usize) -> PyResult<Vec<usize>> {
        checked(self.0.subtree(node)).map(<[usize]>::to_vec)
    }

    fn ancestors(&self, py: Python<'_>, node: usize) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.ancestors(node)))
    }

    fn leaves(&self, py: Python<'_>) -> Vec<usize> {
        py.detach(|| self.0.leaves())
    }

    fn is_ancestor(&self, ancestor: usize, node: usize) -> PyResult<bool> {
        checked(self.0.is_ancestor(ancestor, node))
    }

    fn lca(&self, a: usize, b: usize) -> PyResult<usize> {
        checked(self.0.lca(a, b))
    }

    fn distance(&self, a: usize, b: usize) -> PyResult<usize> {
        checked(self.0.distance(a, b))
    }

    fn postorder(&self, py: Python<'_>) -> Vec<usize> {
        py.detach(|| self.0.postorder())
    }

    fn diameter(&self, py: Python<'_>) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.diameter()))
    }

    fn is_isomorphic(&self, py: Python<'_>, other: &CoreTree) -> bool {
        py.detach(|| self.0.is_isomorphic(&other.0))
    }

    fn path(&self, py: Python<'_>, a: usize, b: usize) -> PyResult<Vec<usize>> {
        checked(py.detach(|| self.0.path(a, b)))
    }
}

#[pymodule]
fn _core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<CoreGraph>()?;
    module.add_class::<CoreTree>()?;
    Ok(())
}
