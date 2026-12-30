//! Suppression of single, additive count tables. All positions are row-major.
use std::collections::{BTreeMap, BTreeSet, VecDeque};
type Result<T> = std::result::Result<T, i32>;
const INVALID: i32 = 1;
const UNSAFE: i32 = 2;
const LIMIT: i32 = 3;
const MAX: i64 = i32::MAX as i64;
const WORK: usize = 1_000_000;
const ATTEMPTS: usize = 64;
type Mask = Vec<usize>;
type Rank = (usize, i64, Mask);
struct Policy {
    rows: usize,
    cols: usize,
    axes: i32,
    threshold: i64,
    zero: bool,
    width: i64,
}
impl Policy {
    fn primary(&self, x: i64) -> bool {
        x <= self.threshold && (self.zero || x > 0)
    }
    fn nodes(&self) -> usize {
        self.rows + self.cols + 2
    }
    // An unconstrained axis uses one shared vertex to absorb changes.
    fn ends(&self, k: usize) -> (usize, usize) {
        (
            if self.axes & 1 != 0 {
                k / self.cols
            } else {
                self.rows
            },
            self.rows
                + 1
                + if self.axes & 2 != 0 {
                    k % self.cols
                } else {
                    self.cols
                },
        )
    }
    fn public(&self, v: usize) -> bool {
        v != self.rows && v != self.nodes() - 1
    }
}
mod audit;
mod flow;
mod large;
mod linked;
mod search;
use search::next;
mod replay;
use replay::exact;

fn suppress(p: &Policy, x: &[i64], preview: bool) -> Result<Mask> {
    let primary: Mask = (0..x.len()).filter(|&k| p.primary(x[k])).collect();
    if preview || primary.is_empty() {
        return Ok(primary);
    }
    if p.axes == 0 {
        // With no public equations the mask itself reveals the primary range.
        let choices = p.threshold + if p.zero { 1 } else { 0 };
        return if choices > p.width {
            Ok(primary)
        } else {
            Err(UNSAFE)
        };
    }
    if p.axes == 3 {
        match large::both(p, x, primary) {
            Err(LIMIT) if x.len() <= 64 => {}
            result => return result,
        }
    } else if x.len() > 64 {
        return large::lines(p, x);
    }
    exact(p, x)
}

fn parse(words: [i32; 8]) -> Result<(usize, Policy, bool)> {
    let [n, r, c, axes, t, z, min, preview] = words;
    if !(1..=1_000_000).contains(&n)
        || r <= 0
        || c <= 0
        || r.checked_mul(c) != Some(n)
        || !(0..=3).contains(&axes)
        || t < 0
        || !(0..=1).contains(&z)
        || !(2..=100).contains(&min)
        || !(0..=1).contains(&preview)
    {
        return Err(INVALID);
    }
    let p = Policy {
        rows: r as usize,
        cols: c as usize,
        axes,
        threshold: t as i64,
        zero: z == 1,
        width: min as i64 - 1,
    };
    Ok((n as usize, p, preview == 1))
}

/// # Safety
/// Provide disjoint buffers of eight configuration words, n counts,
/// n writable mask words and one writable status word, all signed 32-bit.
/// On failure no mask is written.
#[no_mangle]
pub unsafe extern "C" fn ts_v1(
    config: *const i32,
    data: *const i32,
    out: *mut i32,
    status: *mut i32,
) {
    if status.is_null() {
        return;
    }
    *status = INVALID;
    if config.is_null() || data.is_null() || out.is_null() {
        return;
    }
    *status = std::panic::catch_unwind(|| -> Result<()> {
        let (n, p, preview) = parse(*(config as *const [i32; 8]))?;
        let x: Vec<i64> = std::slice::from_raw_parts(data, n)
            .iter()
            .map(|&v| v as i64)
            .collect();
        if x.iter().any(|&v| v < 0) {
            return Err(INVALID);
        }
        let mask = suppress(&p, &x, preview)?;
        let dst = std::slice::from_raw_parts_mut(out, n);
        dst.fill(0);
        for k in mask {
            dst[k] = 1
        }
        Ok(())
    })
    .unwrap_or(Err(4))
    .err()
    .unwrap_or(0)
}
#[cfg(test)]
#[path = "../tests/rust/grids.rs"]
mod grids;
#[cfg(test)]
#[path = "../tests/rust/oracle.rs"]
mod oracle;
