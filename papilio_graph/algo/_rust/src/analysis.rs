use crate::graph::{Graph, Result};

struct Frame {
    node: usize,
    edge: Option<(usize, usize)>,
    next: usize,
    children: usize,
}

impl Graph {
    /// Iterative low-link traversal. The parent edge ID matters in multigraphs.
    pub(crate) fn cuts(&self) -> Result<(Vec<usize>, Vec<usize>)> {
        if self.directed {
            return Err("Bridges and articulation points require an undirected graph.");
        }
        let mut time = 0;
        let mut discovery = vec![usize::MAX; self.size];
        let mut low = vec![0; self.size];
        let mut cut = vec![false; self.size];
        let mut bridges = Vec::new();
        let mut stack = Vec::<Frame>::new();
        for start in 0..self.size {
            if discovery[start] != usize::MAX {
                continue;
            }
            discovery[start] = time;
            low[start] = time;
            time += 1;
            stack.push(Frame {
                node: start,
                edge: None,
                next: 0,
                children: 0,
            });
            while let Some(frame) = stack.last_mut() {
                let node = frame.node;
                if let Some(arc) = self.csr.at(node).get(frame.next).copied() {
                    frame.next += 1;
                    if frame.edge.is_some_and(|(_, id)| id == arc.id) {
                        continue;
                    }
                    if discovery[arc.target] == usize::MAX {
                        frame.children += 1;
                        discovery[arc.target] = time;
                        low[arc.target] = time;
                        time += 1;
                        stack.push(Frame {
                            node: arc.target,
                            edge: Some((node, arc.id)),
                            next: 0,
                            children: 0,
                        });
                    } else {
                        low[node] = low[node].min(discovery[arc.target]);
                    }
                    continue;
                }
                let done = stack.pop().expect("stack is nonempty");
                if let Some((parent, id)) = done.edge {
                    low[parent] = low[parent].min(low[node]);
                    if low[node] > discovery[parent] {
                        bridges.push(id);
                    }
                    if low[node] >= discovery[parent]
                        && stack.last().is_some_and(|parent| parent.edge.is_some())
                    {
                        cut[parent] = true;
                    }
                } else if done.children > 1 {
                    cut[node] = true;
                }
            }
        }
        bridges.sort_unstable();
        let points = cut
            .into_iter()
            .enumerate()
            .filter_map(|(id, is_cut)| is_cut.then_some(id))
            .collect();
        Ok((bridges, points))
    }

    pub(crate) fn pagerank(&self, damping: f64, tolerance: f64, steps: usize) -> Result<Vec<f64>> {
        if !(0.0..1.0).contains(&damping) || !(tolerance.is_finite() && tolerance > 0.0) {
            return Err("PageRank needs 0 <= damping < 1 and a positive finite tolerance.");
        }
        if steps == 0 || self.has_negative {
            return Err("PageRank needs nonnegative weights and at least one iteration.");
        }
        if self.size == 0 {
            return Ok(Vec::new());
        }

        let mut totals: Vec<f64> = Vec::with_capacity(self.size);
        let mut fractions = Vec::with_capacity(self.csr.arcs.len());
        for source in 0..self.size {
            let arcs = self.csr.at(source);
            let sum = arcs.iter().map(|arc| self.edges[arc.id].weight).sum();
            totals.push(sum);
            fractions.extend(arcs.iter().map(|arc| {
                if sum > 0.0 {
                    self.edges[arc.id].weight / sum
                } else {
                    0.0
                }
            }));
        }
        if totals.iter().any(|sum| !sum.is_finite()) {
            return Err("Outgoing weight sum exceeded the floating-point range.");
        }

        let count = self.size as f64;
        let mut current = vec![1.0 / count; self.size];
        let mut next = vec![0.0; self.size];
        for _ in 0..steps {
            let dangling: f64 = current
                .iter()
                .zip(&totals)
                .filter_map(|(&rank, &total)| (total == 0.0).then_some(rank))
                .sum();
            next.fill(((1.0 - damping) + damping * dangling) / count);
            for (source, &rank) in current.iter().enumerate() {
                let offset = self.csr.offsets[source];
                for (i, arc) in self.csr.at(source).iter().enumerate() {
                    next[arc.target] += (damping * rank) * fractions[offset + i];
                }
            }
            let error: f64 = next.iter().zip(&current).map(|(a, b)| (a - b).abs()).sum();
            if error < count * tolerance {
                return Ok(next);
            }
            std::mem::swap(&mut current, &mut next);
        }
        Err("PageRank did not converge within the iteration limit.")
    }
}
