use std::collections::VecDeque;
use std::sync::OnceLock;

pub(crate) type Result<T> = std::result::Result<T, &'static str>;

#[derive(Clone, Copy)]
pub(crate) struct Edge {
    pub(crate) source: usize,
    pub(crate) target: usize,
    pub(crate) weight: f64,
}

#[derive(Clone, Copy, Default)]
pub(crate) struct Arc {
    pub(crate) target: usize,
    pub(crate) id: usize,
}

pub(crate) struct Csr {
    pub(crate) offsets: Vec<usize>,
    pub(crate) arcs: Vec<Arc>,
}

impl Csr {
    pub(crate) fn new(nodes: usize, edges: &[Edge], directed: bool, reverse: bool) -> Self {
        let mut offsets = vec![0; nodes + 1];
        let endpoints = |edge: Edge| {
            if reverse {
                (edge.target, edge.source)
            } else {
                (edge.source, edge.target)
            }
        };
        for &edge in edges {
            let (source, target) = endpoints(edge);
            offsets[source + 1] += 1;
            if !directed && source != target {
                offsets[target + 1] += 1;
            }
        }
        for i in 1..offsets.len() {
            offsets[i] += offsets[i - 1];
        }
        let mut arcs = vec![Arc::default(); offsets[nodes]];
        let mut cursor = offsets[..nodes].to_vec();
        let mut push = |source: usize, target, id| {
            arcs[cursor[source]] = Arc { target, id };
            cursor[source] += 1;
        };
        for (id, &edge) in edges.iter().enumerate() {
            let (source, target) = endpoints(edge);
            push(source, target, id);
            if !directed && source != target {
                push(target, source, id);
            }
        }
        Self { offsets, arcs }
    }

    pub(crate) fn at(&self, node: usize) -> &[Arc] {
        &self.arcs[self.offsets[node]..self.offsets[node + 1]]
    }

    fn walk_depth(&self, start: usize, seen: &mut [bool], order: &mut Vec<usize>, finish: bool) {
        let mut stack = vec![(start, self.offsets[start])];
        seen[start] = true;
        if !finish {
            order.push(start);
        }
        while let Some((node, next)) = stack.last_mut() {
            if *next == self.offsets[*node + 1] {
                if finish {
                    order.push(*node);
                }
                stack.pop();
                continue;
            }
            let target = self.arcs[*next].target;
            *next += 1;
            if !seen[target] {
                seen[target] = true;
                if !finish {
                    order.push(target);
                }
                stack.push((target, self.offsets[target]));
            }
        }
    }
}

pub(crate) struct Graph {
    pub(crate) size: usize,
    pub(crate) directed: bool,
    pub(crate) edges: Vec<Edge>,
    pub(crate) csr: Csr,
    pub(crate) weighted: bool,
    pub(crate) has_negative: bool,
    incoming: OnceLock<Csr>,
}

impl Graph {
    pub(crate) fn new(size: usize, edges: Vec<Edge>, directed: bool) -> Result<Self> {
        let mut has_negative = false;
        let mut weighted = false;
        for edge in &edges {
            if edge.source >= size || edge.target >= size {
                return Err("Edge endpoint is outside the graph.");
            }
            if !edge.weight.is_finite() {
                return Err("Edge weights must be finite.");
            }
            has_negative |= edge.weight < 0.0;
            weighted |= edge.weight != 1.0;
        }
        let csr = Csr::new(size, &edges, directed, false);
        Ok(Self {
            size,
            directed,
            edges,
            csr,
            weighted,
            has_negative,
            incoming: OnceLock::new(),
        })
    }

    pub(crate) fn validate(&self, node: usize) -> Result<()> {
        if node < self.size {
            Ok(())
        } else {
            Err("Node index is outside the graph.")
        }
    }

    pub(crate) fn neighbors(&self, node: usize) -> Result<Vec<usize>> {
        self.validate(node)?;
        Ok(self.csr.at(node).iter().map(|arc| arc.target).collect())
    }

    pub(crate) fn bfs(&self, start: usize) -> Result<Vec<usize>> {
        self.validate(start)?;
        let mut seen = vec![false; self.size];
        let mut order = vec![start];
        seen[start] = true;
        let mut cursor = 0;
        while cursor < order.len() {
            for arc in self.csr.at(order[cursor]) {
                if !seen[arc.target] {
                    seen[arc.target] = true;
                    order.push(arc.target);
                }
            }
            cursor += 1;
        }
        Ok(order)
    }

    pub(crate) fn dfs(&self, start: usize) -> Result<Vec<usize>> {
        self.validate(start)?;
        let mut seen = vec![false; self.size];
        let mut order = Vec::new();
        self.csr.walk_depth(start, &mut seen, &mut order, false);
        Ok(order)
    }

    pub(crate) fn components(&self, strong: bool) -> Vec<Vec<usize>> {
        if self.directed && strong {
            let incoming = self
                .incoming
                .get_or_init(|| Csr::new(self.size, &self.edges, true, true));
            let mut seen = vec![false; self.size];
            let mut post = Vec::with_capacity(self.size);
            for root in 0..self.size {
                if !seen[root] {
                    self.csr.walk_depth(root, &mut seen, &mut post, true);
                }
            }
            seen.fill(false);
            let mut groups = Vec::new();
            for node in post.into_iter().rev() {
                if !seen[node] {
                    let mut group = Vec::new();
                    incoming.walk_depth(node, &mut seen, &mut group, false);
                    groups.push(group);
                }
            }
            groups
        } else {
            let mut sets = Sets::new(self.size);
            for edge in &self.edges {
                sets.join(edge.source, edge.target);
            }
            let mut labels = vec![usize::MAX; self.size];
            let mut groups: Vec<Vec<usize>> = Vec::new();
            for node in 0..self.size {
                let root = sets.root(node);
                if labels[root] == usize::MAX {
                    labels[root] = groups.len();
                    groups.push(Vec::new());
                }
                groups[labels[root]].push(node);
            }
            groups
        }
    }

    pub(crate) fn topological(&self) -> Result<Vec<usize>> {
        if !self.directed {
            return Err("Topological order requires a directed graph.");
        }
        let mut indegree = vec![0; self.size];
        for edge in &self.edges {
            indegree[edge.target] += 1;
        }
        let mut pending: VecDeque<_> = (0..self.size).filter(|&n| indegree[n] == 0).collect();
        let mut order = Vec::with_capacity(self.size);
        while let Some(node) = pending.pop_front() {
            order.push(node);
            for arc in self.csr.at(node) {
                indegree[arc.target] -= 1;
                if indegree[arc.target] == 0 {
                    pending.push_back(arc.target);
                }
            }
        }
        if order.len() == self.size {
            Ok(order)
        } else {
            Err("Graph contains a directed cycle.")
        }
    }

    pub(crate) fn forest(&self) -> Result<Vec<usize>> {
        if self.directed {
            return Err("A minimum spanning forest requires an undirected graph.");
        }
        let mut order: Vec<_> = (0..self.edges.len()).collect();
        order.sort_unstable_by(|&a, &b| {
            self.edges[a]
                .weight
                .total_cmp(&self.edges[b].weight)
                .then_with(|| a.cmp(&b))
        });
        let mut sets = Sets::new(self.size);
        order.retain(|&id| {
            let edge = self.edges[id];
            sets.join(edge.source, edge.target)
        });
        Ok(order)
    }
}

struct Sets {
    parents: Vec<usize>,
    ranks: Vec<u8>,
}

impl Sets {
    fn new(nodes: usize) -> Self {
        Self {
            parents: (0..nodes).collect(),
            ranks: vec![0; nodes],
        }
    }

    fn root(&mut self, mut node: usize) -> usize {
        while self.parents[node] != node {
            self.parents[node] = self.parents[self.parents[node]];
            node = self.parents[node];
        }
        node
    }

    fn join(&mut self, left: usize, right: usize) -> bool {
        let mut left = self.root(left);
        let mut right = self.root(right);
        if left == right {
            return false;
        }
        if self.ranks[left] < self.ranks[right] {
            std::mem::swap(&mut left, &mut right);
        }
        self.parents[right] = left;
        if self.ranks[left] == self.ranks[right] {
            self.ranks[left] += 1;
        }
        true
    }
}
