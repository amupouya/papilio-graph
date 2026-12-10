use crate::graph::{Graph, Result};

pub(crate) const COUNT_OVERFLOW: &str = "Walk count exceeds 128 bits; supply a modulus.";

trait Algebra {
    type Value: Copy + PartialEq;

    fn zero(&self) -> Self::Value;
    fn one(&self) -> Self::Value;
    fn edge(&self, weight: f64) -> Self::Value;
    fn accumulate(
        &self,
        output: &mut Self::Value,
        left: Self::Value,
        right: Self::Value,
    ) -> Result<()>;
}

struct Counts(Option<u64>);

impl Algebra for Counts {
    type Value = u128;

    fn zero(&self) -> u128 {
        0
    }

    fn one(&self) -> u128 {
        u128::from(self.0 != Some(1))
    }

    fn edge(&self, _: f64) -> u128 {
        self.one()
    }

    fn accumulate(&self, output: &mut u128, left: u128, right: u128) -> Result<()> {
        *output = if let Some(modulus) = self.0 {
            let modulus = u128::from(modulus);
            let product = (left * right) % modulus;
            (*output + product) % modulus
        } else {
            left.checked_mul(right)
                .and_then(|value| output.checked_add(value))
                .ok_or(COUNT_OVERFLOW)?
        };
        Ok(())
    }
}

struct MinPlus;

impl Algebra for MinPlus {
    type Value = f64;

    fn zero(&self) -> f64 {
        f64::INFINITY
    }

    fn one(&self) -> f64 {
        0.0
    }

    fn edge(&self, weight: f64) -> f64 {
        weight
    }

    fn accumulate(&self, output: &mut f64, left: f64, right: f64) -> Result<()> {
        let candidate = left + right;
        if !candidate.is_finite() {
            return Err("Walk cost exceeded the supported floating-point range.");
        }
        *output = output.min(candidate);
        Ok(())
    }
}

#[derive(Clone, Copy)]
pub(crate) enum WalkMethod {
    Auto,
    Sparse,
    Matrix,
}

impl WalkMethod {
    pub(crate) fn parse(value: &str) -> Result<Self> {
        match value {
            "auto" => Ok(Self::Auto),
            "sparse" => Ok(Self::Sparse),
            "matrix" => Ok(Self::Matrix),
            _ => Err("Unknown fixed-length walk method."),
        }
    }

    fn matrix<A: Algebra>(self, nodes: usize, arcs: usize, steps: u64) -> bool {
        match self {
            Self::Matrix => true,
            Self::Sparse => false,
            Self::Auto => {
                let n = nodes as u128;
                let cells = n * n;
                let bytes = cells.saturating_mul(2 * std::mem::size_of::<A::Value>() as u128);
                let rounds = u128::from(u64::BITS - steps.leading_zeros());
                let dense = cells.saturating_mul(n).saturating_mul(rounds);
                let sparse = (n + arcs as u128) * u128::from(steps);
                bytes <= 32 * 1024 * 1024 && dense < sparse
            }
        }
    }
}

impl Graph {
    pub(crate) fn walk_count(
        &self,
        source: usize,
        target: usize,
        steps: u64,
        modulus: Option<u64>,
        method: WalkMethod,
    ) -> Result<u128> {
        if modulus == Some(0) {
            return Err("Walk count modulus must be positive.");
        }
        self.walk_value(source, target, steps, method, Counts(modulus))
    }

    pub(crate) fn shortest_walk(
        &self,
        source: usize,
        target: usize,
        steps: u64,
        method: WalkMethod,
    ) -> Result<Option<f64>> {
        let cost = self.walk_value(source, target, steps, method, MinPlus)?;
        Ok(cost.is_finite().then_some(cost))
    }

    fn walk_value<A: Algebra>(
        &self,
        source: usize,
        target: usize,
        steps: u64,
        method: WalkMethod,
        algebra: A,
    ) -> Result<A::Value> {
        self.validate(source)?;
        self.validate(target)?;
        if steps == 0 {
            return Ok(if source == target {
                algebra.one()
            } else {
                algebra.zero()
            });
        }
        let mut current = vec![algebra.zero(); self.size];
        current[source] = algebra.one();
        if method.matrix::<A>(self.size, self.csr.arcs.len(), steps) {
            power(self, current, steps, &algebra).map(|row| row[target])
        } else {
            let mut next = vec![algebra.zero(); self.size];
            for _ in 0..steps {
                let mut has_frontier = false;
                for (source, &value) in current.iter().enumerate() {
                    if value == algebra.zero() {
                        continue;
                    }
                    has_frontier = true;
                    for arc in self.csr.at(source) {
                        let edge = algebra.edge(self.edges[arc.id].weight);
                        algebra.accumulate(&mut next[arc.target], value, edge)?;
                    }
                }
                if !has_frontier {
                    return Ok(algebra.zero());
                }
                std::mem::swap(&mut current, &mut next);
                next.fill(algebra.zero());
            }
            Ok(current[target])
        }
    }
}

fn multiply_row<A: Algebra>(
    algebra: &A,
    left: &[A::Value],
    right: &[A::Value],
    result: &mut [A::Value],
) -> Result<()> {
    for (&a, row) in left.iter().zip(right.chunks_exact(left.len())) {
        if a != algebra.zero() {
            for (&b, out) in row.iter().zip(&mut *result) {
                if b != algebra.zero() {
                    algebra.accumulate(out, a, b)?;
                }
            }
        }
    }
    Ok(())
}

fn power<A: Algebra>(
    graph: &Graph,
    mut row: Vec<A::Value>,
    mut steps: u64,
    algebra: &A,
) -> Result<Vec<A::Value>> {
    let size = graph.size;
    let cells = size
        .checked_mul(size)
        .ok_or("Fixed-length adjacency matrix is too large.")?;
    let allocate = || -> Result<Vec<A::Value>> {
        let mut matrix = Vec::new();
        matrix
            .try_reserve_exact(cells)
            .map_err(|_| "Cannot allocate the fixed-length adjacency matrix.")?;
        matrix.resize(cells, algebra.zero());
        Ok(matrix)
    };
    let mut matrix = allocate()?;
    for (source, row) in matrix.chunks_exact_mut(size).enumerate() {
        for arc in graph.csr.at(source) {
            let edge = algebra.edge(graph.edges[arc.id].weight);
            algebra.accumulate(&mut row[arc.target], algebra.one(), edge)?;
        }
    }
    let mut squared = if steps > 1 { allocate()? } else { Vec::new() };
    let mut next = vec![algebra.zero(); size];
    while steps != 0 {
        if steps & 1 != 0 {
            multiply_row(algebra, &row, &matrix, &mut next)?;
            std::mem::swap(&mut row, &mut next);
            next.fill(algebra.zero());
        }
        steps >>= 1;
        if steps != 0 {
            for (left, output) in matrix
                .chunks_exact(size)
                .zip(squared.chunks_exact_mut(size))
            {
                multiply_row(algebra, left, &matrix, output)?;
            }
            std::mem::swap(&mut matrix, &mut squared);
            squared.fill(algebra.zero());
        }
    }
    Ok(row)
}
