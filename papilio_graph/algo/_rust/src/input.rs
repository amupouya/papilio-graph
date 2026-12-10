use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyInt, PyList, PyTuple};

use crate::graph::Edge;

pub(crate) fn graph_input<'py>(
    py: Python<'py>,
    edges: &Bound<'py, PyAny>,
    nodes: &Bound<'py, PyAny>,
    dense: Option<usize>,
) -> PyResult<(Bound<'py, PyDict>, Vec<Edge>)> {
    let labels = PyDict::new(py);
    for (index, node) in nodes.try_iter()?.enumerate() {
        let node = node?;
        if dense.is_some() {
            labels.set_item(node, index)?;
        } else {
            intern(&labels, &node, None)?;
        }
    }

    let capacity = edges.cast_exact::<PyList>().map_or(0, |rows| rows.len());
    let mut result = Vec::with_capacity(capacity);
    for row in edges.try_iter()? {
        let row = row?;
        if let Ok(tuple) = row.cast_exact::<PyTuple>() {
            let count = tuple.len();
            check_shape(count)?;
            let source = tuple.get_borrowed_item(0)?;
            let target = tuple.get_borrowed_item(1)?;
            let weight = if count == 3 {
                tuple.get_borrowed_item(2)?.extract()?
            } else {
                1.0
            };
            result.push(edge(&labels, &source, &target, weight, dense)?);
        } else {
            // Preserve non-tuple sequences and tuple subclasses without relying
            // on their indexing or consuming an unbounded bad record.
            let parts = row.try_iter()?.take(4).collect::<PyResult<Vec<_>>>()?;
            check_shape(parts.len())?;
            let weight = if parts.len() == 3 {
                parts[2].extract()?
            } else {
                1.0
            };
            result.push(edge(&labels, &parts[0], &parts[1], weight, dense)?);
        }
    }
    Ok((labels, result))
}

#[inline]
fn intern(
    labels: &Bound<'_, PyDict>,
    key: &Bound<'_, PyAny>,
    dense: Option<usize>,
) -> PyResult<usize> {
    // Only keys predeclared by range(n) can bypass the Python label map.
    if let Some(limit) = dense {
        if let Ok(value) = key.cast_exact::<PyInt>() {
            if let Ok(index) = value.extract::<usize>() {
                if index < limit {
                    return Ok(index);
                }
            }
        }
    }
    if let Some(value) = labels.get_item(key)? {
        value.extract()
    } else {
        let index = labels.len();
        labels.set_item(key, index)?;
        Ok(index)
    }
}

fn edge(
    labels: &Bound<'_, PyDict>,
    source: &Bound<'_, PyAny>,
    target: &Bound<'_, PyAny>,
    weight: f64,
    dense: Option<usize>,
) -> PyResult<Edge> {
    Ok(Edge {
        source: intern(labels, source, dense)?,
        target: intern(labels, target, dense)?,
        weight,
    })
}

fn check_shape(count: usize) -> PyResult<()> {
    if count == 2 || count == 3 {
        Ok(())
    } else {
        Err(PyValueError::new_err(
            "Each edge needs two endpoints and an optional weight.",
        ))
    }
}
