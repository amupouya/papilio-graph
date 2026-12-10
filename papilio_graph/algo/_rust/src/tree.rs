use std::collections::HashMap;

use crate::graph::{Csr, Edge, Result};

pub(crate) struct Tree {
    root: usize,
    children: Csr,
    parent: Vec<usize>,
    depth: Vec<usize>,
    order: Vec<usize>,
    start: Vec<usize>,
    size: Vec<usize>,
    head: Vec<usize>,
}

impl Tree {
    pub(crate) fn new(count: usize, root: usize, edges: Vec<(usize, usize)>) -> Result<Self> {
        if root >= count {
            return Err("Root is outside the tree.");
        }
        let mut parent = vec![usize::MAX; count];
        parent[root] = root;
        let mut arcs = Vec::with_capacity(edges.len());
        for (source, target) in edges {
            if source >= count || target >= count {
                return Err("Edge endpoint is outside the tree.");
            }
            if target == root || parent[target] != usize::MAX {
                return Err("The root cannot have a parent and every other node has one parent.");
            }
            parent[target] = source;
            arcs.push(Edge {
                source,
                target,
                weight: 1.0,
            });
        }
        let children = Csr::new(count, &arcs, true, false);
        let mut order = Vec::with_capacity(count);
        let mut start = vec![0; count];
        let mut depth = vec![0; count];
        let mut stack = vec![root];
        while let Some(node) = stack.pop() {
            start[node] = order.len();
            order.push(node);
            for arc in children.at(node).iter().rev() {
                depth[arc.target] = depth[node] + 1;
                stack.push(arc.target);
            }
        }
        if order.len() != count {
            return Err("Every tree node must be reachable from the root without cycles.");
        }

        // Heavy-light chains provide logarithmic LCA queries with linear storage.
        let mut size = vec![1; count];
        let mut heavy = vec![None; count];
        for &node in order.iter().rev() {
            let mut largest = 0;
            for arc in children.at(node) {
                let child = arc.target;
                size[node] += size[child];
                if size[child] > largest {
                    largest = size[child];
                    heavy[node] = Some(child);
                }
            }
        }
        let mut head = vec![root; count];
        for &node in &order[1..] {
            let above = parent[node];
            head[node] = if heavy[above] == Some(node) {
                head[above]
            } else {
                node
            };
        }
        Ok(Self {
            root,
            children,
            parent,
            depth,
            order,
            start,
            size,
            head,
        })
    }

    fn validate(&self, node: usize) -> Result<()> {
        if node < self.order.len() {
            Ok(())
        } else {
            Err("Node index is outside the tree.")
        }
    }

    pub(crate) fn parent(&self, node: usize) -> Result<Option<usize>> {
        self.validate(node)?;
        Ok((node != self.root).then_some(self.parent[node]))
    }

    pub(crate) fn children(&self, node: usize) -> Result<Vec<usize>> {
        self.validate(node)?;
        Ok(self
            .children
            .at(node)
            .iter()
            .map(|arc| arc.target)
            .collect())
    }

    pub(crate) fn depth(&self, node: usize) -> Result<usize> {
        self.validate(node)?;
        Ok(self.depth[node])
    }

    pub(crate) fn height(&self) -> usize {
        self.depth.iter().copied().max().unwrap_or(0)
    }

    pub(crate) fn subtree(&self, node: usize) -> Result<&[usize]> {
        self.validate(node)?;
        let start = self.start[node];
        Ok(&self.order[start..start + self.size[node]])
    }

    pub(crate) fn ancestors(&self, mut node: usize) -> Result<Vec<usize>> {
        self.validate(node)?;
        let mut items = Vec::with_capacity(self.depth[node]);
        while node != self.root {
            node = self.parent[node];
            items.push(node);
        }
        Ok(items)
    }

    pub(crate) fn leaves(&self) -> Vec<usize> {
        self.order
            .iter()
            .copied()
            .filter(|&n| self.children.at(n).is_empty())
            .collect()
    }

    pub(crate) fn is_ancestor(&self, a: usize, b: usize) -> Result<bool> {
        self.validate(a)?;
        self.validate(b)?;
        let start = self.start[a];
        Ok((start..start + self.size[a]).contains(&self.start[b]))
    }

    pub(crate) fn lca(&self, mut a: usize, mut b: usize) -> Result<usize> {
        self.validate(a)?;
        self.validate(b)?;
        while self.head[a] != self.head[b] {
            let head_a = self.head[a];
            let head_b = self.head[b];
            if self.depth[head_a] > self.depth[head_b] {
                a = self.parent[head_a];
            } else {
                b = self.parent[head_b];
            }
        }
        Ok(if self.depth[a] <= self.depth[b] { a } else { b })
    }

    pub(crate) fn distance(&self, a: usize, b: usize) -> Result<usize> {
        let ancestor = self.lca(a, b)?;
        Ok((self.depth[a] - self.depth[ancestor]) + (self.depth[b] - self.depth[ancestor]))
    }

    pub(crate) fn postorder(&self) -> Vec<usize> {
        let mut order = Vec::with_capacity(self.order.len());
        let mut stack = vec![(self.root, false)];
        while let Some((node, expanded)) = stack.pop() {
            if expanded {
                order.push(node);
            } else {
                stack.push((node, true));
                stack.extend(
                    self.children
                        .at(node)
                        .iter()
                        .rev()
                        .map(|arc| (arc.target, false)),
                );
            }
        }
        order
    }

    fn farthest(&self, start: usize) -> usize {
        let mut best = (start, 0);
        let mut stack = vec![(start, start, 0)];
        while let Some((node, previous, distance)) = stack.pop() {
            if distance > best.1 {
                best = (node, distance);
            }
            if node != self.root && self.parent[node] != previous {
                stack.push((self.parent[node], node, distance + 1));
            }
            for arc in self.children.at(node).iter().rev() {
                if arc.target != previous {
                    stack.push((arc.target, node, distance + 1));
                }
            }
        }
        best.0
    }

    pub(crate) fn diameter(&self) -> Result<Vec<usize>> {
        let start = self.farthest(self.root);
        self.path(start, self.farthest(start))
    }

    fn shape(&self, interned: &mut HashMap<Vec<usize>, usize>) -> usize {
        let mut shape = vec![0; self.order.len()];
        for &node in self.order.iter().rev() {
            let arcs = self.children.at(node);
            let mut children: Vec<_> = arcs.iter().map(|arc| shape[arc.target]).collect();
            children.sort_unstable();
            let next = interned.len();
            shape[node] = *interned.entry(children).or_insert(next);
        }
        shape[self.root]
    }

    pub(crate) fn is_isomorphic(&self, other: &Self) -> bool {
        if self.order.len() != other.order.len() {
            return false;
        }
        let mut interned = HashMap::new();
        self.shape(&mut interned) == other.shape(&mut interned)
    }

    pub(crate) fn path(&self, mut a: usize, mut b: usize) -> Result<Vec<usize>> {
        let ancestor = self.lca(a, b)?;
        let mut result = Vec::new();
        while a != ancestor {
            result.push(a);
            a = self.parent[a];
        }
        result.push(ancestor);
        let split = result.len();
        while b != ancestor {
            result.push(b);
            b = self.parent[b];
        }
        result[split..].reverse();
        Ok(result)
    }
}
