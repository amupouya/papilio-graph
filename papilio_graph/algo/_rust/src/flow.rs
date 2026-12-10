use std::collections::VecDeque;

use crate::graph::{Graph, Result};

#[derive(Clone, Copy)]
struct Arc {
    to: usize,
    opposite: usize,
    remaining: f64,
}

struct Residual {
    arcs: Vec<Vec<Arc>>,
}

impl Residual {
    fn new(nodes: usize) -> Self {
        Self {
            arcs: vec![Vec::new(); nodes],
        }
    }

    fn add(&mut self, from: usize, to: usize, capacity: f64) -> usize {
        let id = self.arcs[from].len();
        let opposite = self.arcs[to].len();
        self.arcs[from].push(Arc {
            to,
            opposite,
            remaining: capacity,
        });
        self.arcs[to].push(Arc {
            to: from,
            opposite: id,
            remaining: 0.0,
        });
        id
    }

    fn levels(&self, source: usize, levels: &mut [usize]) {
        levels.fill(usize::MAX);
        levels[source] = 0;
        let mut queue = VecDeque::from([source]);
        while let Some(from) = queue.pop_front() {
            for edge in &self.arcs[from] {
                if edge.remaining > 0.0 && levels[edge.to] == usize::MAX {
                    levels[edge.to] = levels[from] + 1;
                    queue.push_back(edge.to);
                }
            }
        }
    }

    fn augment(
        &mut self,
        source: usize,
        sink: usize,
        levels: &[usize],
        cursor: &mut [usize],
        path: &mut Vec<(usize, usize)>,
    ) -> f64 {
        let mut node = source;
        path.clear();
        while node != sink {
            let index = cursor[node];
            match self.arcs[node].get(index) {
                Some(arc) if arc.remaining > 0.0 && levels[arc.to] == levels[node] + 1 => {
                    path.push((node, index));
                    node = arc.to;
                }
                Some(_) => cursor[node] += 1,
                None => match path.pop() {
                    Some((previous, _)) => {
                        cursor[previous] += 1;
                        node = previous;
                    }
                    None => return 0.0,
                },
            }
        }
        let value = path
            .iter()
            .map(|&(from, index)| self.arcs[from][index].remaining)
            .fold(f64::INFINITY, f64::min);
        for &(from, index) in path.iter() {
            let edge = &mut self.arcs[from][index];
            edge.remaining -= value;
            let (to, opposite) = (edge.to, edge.opposite);
            self.arcs[to][opposite].remaining += value;
        }
        value
    }

    fn solve(&mut self, source: usize, sink: usize) -> Result<(f64, Vec<usize>)> {
        let mut levels = vec![0; self.arcs.len()];
        let mut cursor = vec![0; self.arcs.len()];
        let mut path = Vec::new();
        let mut total = 0.0;
        loop {
            self.levels(source, &mut levels);
            if levels[sink] == usize::MAX {
                return Ok((total, levels));
            }
            cursor.fill(0);
            loop {
                let value = self.augment(source, sink, &levels, &mut cursor, &mut path);
                if value == 0.0 {
                    break;
                }
                total += value;
                if !total.is_finite() {
                    return Err("Flow exceeded the supported floating-point range.");
                }
            }
        }
    }

    fn flow(&self, from: usize, index: usize) -> f64 {
        let edge = self.arcs[from][index];
        self.arcs[edge.to][edge.opposite].remaining
    }
}

pub(crate) type Flow = (f64, Vec<usize>, Vec<f64>);

impl Graph {
    pub(crate) fn max_flow(&self, source: usize, sink: usize) -> Result<Flow> {
        self.validate(source)?;
        self.validate(sink)?;
        if !self.directed || self.has_negative || source == sink {
            return Err("Maximum flow needs a directed graph, nonnegative capacities and distinct endpoints.");
        }
        let mut network = Residual::new(self.size);
        let positions: Vec<_> = self
            .edges
            .iter()
            .map(|edge| {
                (edge.source != edge.target && edge.weight > 0.0)
                    .then(|| network.add(edge.source, edge.target, edge.weight))
            })
            .collect();
        let (value, levels) = network.solve(source, sink)?;
        let side = levels
            .into_iter()
            .enumerate()
            .filter_map(|(node, level)| (level != usize::MAX).then_some(node))
            .collect();
        let flows = positions
            .into_iter()
            .zip(&self.edges)
            .map(|(position, edge)| position.map_or(0.0, |id| network.flow(edge.source, id)))
            .collect();
        Ok((value, side, flows))
    }

    pub(crate) fn bipartite_matching(&self, left: Vec<usize>) -> Result<Vec<(usize, usize)>> {
        if self.directed {
            return Err("Bipartite matching requires an undirected graph.");
        }
        let mut side = vec![false; self.size];
        for node in left {
            self.validate(node)?;
            side[node] = true;
        }
        let source = self.size;
        let sink = source + 1;
        let mut network = Residual::new(sink + 1);
        for (node, &is_left) in side.iter().enumerate() {
            if is_left {
                network.add(source, node, 1.0);
            } else {
                network.add(node, sink, 1.0);
            }
        }
        let mut positions = Vec::with_capacity(self.edges.len());
        for edge in &self.edges {
            let (a, b) = (edge.source, edge.target);
            match (side[a], side[b]) {
                (true, false) => positions.push((a, b, network.add(a, b, 1.0))),
                (false, true) => positions.push((b, a, network.add(b, a, 1.0))),
                _ => return Err("Every edge must cross the given bipartition."),
            }
        }
        network.solve(source, sink)?;
        Ok(positions
            .into_iter()
            .filter_map(|(a, b, id)| (network.flow(a, id) > 0.0).then_some((a, b)))
            .collect())
    }
}
