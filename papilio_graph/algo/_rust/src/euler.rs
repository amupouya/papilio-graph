use crate::graph::{Graph, Result};
use crate::routes::Route;

impl Graph {
    fn valid_euler_start(&self, start: usize) -> bool {
        if self.edges.is_empty() {
            return true;
        }
        if self.csr.at(start).is_empty() {
            return false;
        }
        let mut degree = vec![0isize; self.size];
        if self.directed {
            for edge in &self.edges {
                degree[edge.source] += 1;
                degree[edge.target] -= 1;
            }
            let mut positive = 0;
            let mut negative = 0;
            for (node, balance) in degree.into_iter().enumerate() {
                match balance {
                    0 => (),
                    1 if node == start => positive += 1,
                    -1 => negative += 1,
                    _ => return false,
                }
            }
            positive == negative
        } else {
            for edge in &self.edges {
                degree[edge.source] += 1;
                degree[edge.target] += 1;
            }
            let mut odd = degree.iter().filter(|&&d| d % 2 != 0);
            match (odd.next(), odd.next(), odd.next()) {
                (None, None, None) => true,
                (Some(_), Some(_), None) => degree[start] % 2 != 0,
                _ => false,
            }
        }
    }

    pub(crate) fn eulerian_walk(&self, start: usize) -> Result<Option<Route>> {
        self.validate(start)?;
        if !self.valid_euler_start(start) {
            return Ok(None);
        }
        let mut cursor = self.csr.offsets[..self.size].to_vec();
        let mut used = vec![false; self.edges.len()];
        let mut stack = vec![(start, None)];
        let mut nodes = Vec::with_capacity(self.edges.len() + 1);
        let mut edges = Vec::with_capacity(self.edges.len());
        while let Some(&(node, _)) = stack.last() {
            let next = cursor[node];
            if next == self.csr.offsets[node + 1] {
                let (node, incoming) = stack.pop().expect("stack is nonempty");
                nodes.push(node);
                if let Some(id) = incoming {
                    edges.push(id);
                }
            } else {
                cursor[node] += 1;
                let arc = self.csr.arcs[next];
                if !used[arc.id] {
                    used[arc.id] = true;
                    stack.push((arc.target, Some(arc.id)));
                }
            }
        }
        if edges.len() != self.edges.len() {
            return Ok(None);
        }
        nodes.reverse();
        edges.reverse();
        let cost: f64 = edges.iter().map(|&id| self.edges[id].weight).sum();
        if !cost.is_finite() {
            return Err("Eulerian walk cost exceeded the supported floating-point range.");
        }
        Ok(Some((nodes, edges, cost)))
    }
}
