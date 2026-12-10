use std::cmp::Ordering;
use std::collections::{BinaryHeap, VecDeque};

use crate::graph::{Graph, Result};

type Link = (usize, usize);
pub(crate) type Route = (Vec<usize>, Vec<usize>, f64);

#[derive(Clone, Copy)]
pub(crate) enum Method {
    Auto,
    Bfs,
    Dijkstra,
    BellmanFord,
}

impl Method {
    pub(crate) fn parse(value: &str) -> Result<Self> {
        match value {
            "auto" => Ok(Self::Auto),
            "bfs" => Ok(Self::Bfs),
            "dijkstra" => Ok(Self::Dijkstra),
            "bellman_ford" => Ok(Self::BellmanFord),
            _ => Err("Unknown shortest-path method."),
        }
    }
}

struct Search {
    cost: Vec<f64>,
    previous: Vec<Option<Link>>,
}

impl Search {
    fn new(size: usize, start: usize) -> Self {
        let mut cost = vec![f64::INFINITY; size];
        cost[start] = 0.0;
        Self {
            cost,
            previous: vec![None; size],
        }
    }

    fn improve(&mut self, to: usize, from: usize, edge: usize, cost: f64) -> bool {
        if cost < self.cost[to] {
            self.cost[to] = cost;
            self.previous[to] = Some((from, edge));
            true
        } else {
            false
        }
    }

    fn route(self, target: usize) -> Option<Route> {
        let cost = self.cost[target];
        if !cost.is_finite() {
            return None;
        }
        let mut nodes = vec![target];
        let mut edges = Vec::new();
        let mut node = target;
        while let Some((from, edge)) = self.previous[node] {
            nodes.push(from);
            edges.push(edge);
            node = from;
        }
        nodes.reverse();
        edges.reverse();
        Some((nodes, edges, cost))
    }
}

#[derive(Clone, Copy)]
struct Work {
    node: usize,
    cost: f64,
}

impl Eq for Work {}

impl PartialEq for Work {
    fn eq(&self, other: &Self) -> bool {
        self.cmp(other).is_eq()
    }
}

impl Ord for Work {
    fn cmp(&self, other: &Self) -> Ordering {
        other
            .cost
            .total_cmp(&self.cost)
            .then_with(|| other.node.cmp(&self.node))
    }
}

impl PartialOrd for Work {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

fn add(cost: f64, weight: f64) -> Result<f64> {
    let candidate = cost + weight;
    if candidate.is_finite() {
        Ok(candidate)
    } else {
        Err("Path cost exceeded the supported floating-point range.")
    }
}

impl Graph {
    fn hop_costs(&self, start: usize, stop: Option<usize>) -> Search {
        let mut result = Search::new(self.size, start);
        let mut queue = VecDeque::from([start]);
        while let Some(node) = queue.pop_front() {
            if Some(node) == stop {
                break;
            }
            let cost = result.cost[node] + 1.0;
            for arc in self.csr.at(node) {
                if result.improve(arc.target, node, arc.id, cost) {
                    queue.push_back(arc.target);
                }
            }
        }
        result
    }

    fn dijkstra(&self, start: usize, stop: Option<usize>) -> Result<Search> {
        if self.has_negative {
            return Err("Dijkstra requires nonnegative edge weights.");
        }
        let mut result = Search::new(self.size, start);
        let mut queue = BinaryHeap::from([Work {
            node: start,
            cost: 0.0,
        }]);
        while let Some(Work { node, cost }) = queue.pop() {
            if cost > result.cost[node] {
                continue;
            }
            if Some(node) == stop {
                break;
            }
            for arc in self.csr.at(node) {
                let candidate = add(cost, self.edges[arc.id].weight)?;
                if result.improve(arc.target, node, arc.id, candidate) {
                    queue.push(Work {
                        node: arc.target,
                        cost: candidate,
                    });
                }
            }
        }
        Ok(result)
    }

    fn bellman_ford(&self, start: usize) -> Result<Search> {
        let mut result = Search::new(self.size, start);
        for pass in 0..self.size {
            let mut changed = false;
            for node in 0..self.size {
                let cost = result.cost[node];
                if !cost.is_finite() {
                    continue;
                }
                for arc in self.csr.at(node) {
                    let candidate = add(cost, self.edges[arc.id].weight)?;
                    changed |= result.improve(arc.target, node, arc.id, candidate);
                }
            }
            if !changed {
                return Ok(result);
            }
            if pass + 1 == self.size {
                return Err("Source can reach a negative-weight cycle.");
            }
        }
        Ok(result)
    }

    fn search(&self, start: usize, stop: Option<usize>, method: Method) -> Result<Search> {
        self.validate(start)?;
        if let Some(target) = stop {
            self.validate(target)?;
        }
        match method {
            Method::Bfs => Ok(self.hop_costs(start, stop)),
            Method::Dijkstra => self.dijkstra(start, stop),
            Method::BellmanFord => self.bellman_ford(start),
            Method::Auto if self.has_negative => self.bellman_ford(start),
            Method::Auto if self.weighted => self.dijkstra(start, stop),
            Method::Auto => Ok(self.hop_costs(start, stop)),
        }
    }

    pub(crate) fn route(
        &self,
        start: usize,
        target: usize,
        method: Method,
    ) -> Result<Option<Route>> {
        let result = self.search(start, Some(target), method)?;
        Ok(result.route(target))
    }

    pub(crate) fn distances(&self, start: usize, method: Method) -> Result<Vec<(usize, f64)>> {
        let result = self.search(start, None, method)?;
        Ok(result
            .cost
            .into_iter()
            .enumerate()
            .filter(|&(_, cost)| cost.is_finite())
            .collect())
    }
}
