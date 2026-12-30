//! Exact small linked collections. A positive identifier names one underlying
//! count, even when it appears in several tables. Equations and work bounds
//! are public. No assignment-dependent timeout or independent-table fallback.
use super::{parse, Policy, Result, INVALID, LIMIT, MAX, UNSAFE};
use std::cmp::Reverse;
use std::collections::{BTreeMap, BTreeSet};

const MAX_IDS: usize = 12;
const MAX_ENTRIES: usize = 64;
const MAX_PAIRS: usize = 250_000;

struct Equation {
    ids: Vec<usize>,
    sum: i64,
}

struct Universe {
    equations: Vec<Equation>,
    values: Vec<Vec<i32>>,
    work: usize,
}

impl Universe {
    // Values assigned in first occurrence order. Every variable belongs
    // to a declared equation, so there is always a finite upper bound.
    fn enumerate(&mut self, y: &mut [i32], i: usize) -> Result<()> {
        self.work = self.work.checked_sub(1).ok_or(LIMIT)?;
        if i == y.len() {
            if (self.values.len() + 1) * (1 << i) > MAX_PAIRS {
                return Err(LIMIT);
            }
            self.values.push(y.to_vec());
            return Ok(());
        }
        let (mut low, mut high) = (0, MAX);
        for eq in &self.equations {
            if !eq.ids.contains(&i) {
                continue;
            }
            let mut left = eq.sum;
            let mut later = 0;
            for &j in &eq.ids {
                if j < i {
                    left -= y[j] as i64
                } else if j > i {
                    later += 1
                }
            }
            high = high.min(left);
            low = low.max(left - later * MAX);
        }
        for value in low..=high {
            y[i] = value as i32;
            self.enumerate(y, i + 1)?;
        }
        Ok(())
    }
}

// Reverse the bits so the first differing position wins a tie. Repeated
// identifiers never alter the first difference, only the two costs.
fn bit(id: usize) -> u16 {
    1 << (MAX_IDS - 1 - id)
}
type Key = (usize, i64, Reverse<u16>, Vec<i32>);

fn choose(
    p: &Policy,
    equations: Vec<Equation>,
    actual: &[i32],
    positions: &[usize],
) -> Result<Vec<i32>> {
    let mut space = Universe {
        equations,
        values: Vec::new(),
        work: 250_000,
    };
    space.enumerate(&mut vec![0; actual.len()], 0)?;
    let mut groups: BTreeMap<Key, Vec<usize>> = BTreeMap::new();
    let mut copies = vec![0; actual.len()];
    for &j in positions {
        copies[j] += 1usize
    }
    for (index, row) in space.values.iter().enumerate() {
        let mut required = 0;
        let mut optional = 0;
        for (j, &x) in row.iter().enumerate() {
            if p.primary(x as i64) {
                required |= bit(j)
            } else {
                optional |= bit(j)
            }
        }
        let mut subset = optional;
        loop {
            let mask = required | subset;
            let (mut cost, mut sum) = (0usize, 0i64);
            let mut visible = Vec::new();
            for (j, &v) in row.iter().enumerate() {
                if mask & bit(j) != 0 {
                    cost += copies[j];
                    sum += v as i64 * copies[j] as i64;
                } else {
                    visible.push(v)
                }
            }
            // Since every table has at least one complete set of public
            // margins, its total is fixed. Thus the hidden sum is constant
            // throughout a group with the same visible counts and mask.
            groups
                .entry((cost, sum, Reverse(mask), visible))
                .or_default()
                .push(index);
            if subset == 0 {
                break;
            }
            subset = (subset - 1) & optional;
        }
    }
    let mut assigned = vec![false; space.values.len()];
    for ((_, _, Reverse(mask), _), mut ids) in groups {
        // Discard inputs which would already have published a better
        // pattern. All remaining members give the same observation.
        ids.retain(|&j| !assigned[j]);
        if ids.is_empty() {
            continue;
        }
        if (0..actual.len()).any(|j| {
            mask & bit(j) != 0
                && ids
                    .iter()
                    .map(|&i| space.values[i][j])
                    .collect::<BTreeSet<_>>()
                    .len()
                    <= p.width as usize
        }) {
            continue;
        }
        for i in ids {
            if space.values[i] == actual {
                return Ok(positions
                    .iter()
                    .map(|&j| i32::from(mask & bit(j) != 0))
                    .collect());
            }
            assigned[i] = true;
        }
    }
    Err(UNSAFE)
}

fn linked(p: &Policy, shapes: &[i32], data: &[i32], ids: &[i32]) -> Result<Vec<i32>> {
    let mut actual = Vec::new();
    let mut positions = Vec::new();
    let mut equations = Vec::new();
    let mut map = BTreeMap::new();
    for shape in shapes.chunks_exact(2) {
        let (r, c) = (shape[0], shape[1]);
        if r <= 0
            || c <= 0
            || r.checked_mul(c).ok_or(INVALID)? as usize > data.len() - positions.len()
        {
            return Err(INVALID);
        }
        let (r, c) = (r as usize, c as usize);
        let start = positions.len();
        let mut unique = BTreeSet::new();
        for k in start..start + r * c {
            if ids[k] <= 0 || !unique.insert(ids[k]) || data[k] < 0 {
                return Err(INVALID);
            }
            let j = *map.entry(ids[k]).or_insert_with(|| {
                actual.push(data[k]);
                actual.len() - 1
            });
            if actual[j] != data[k] {
                return Err(INVALID);
            }
            positions.push(j);
        }
        let mut add = |start: usize, step: usize, n: usize| {
            let ids: Vec<_> = (0..n)
                .map(|offset| positions[start + offset * step])
                .collect();
            let sum = ids.iter().map(|&j| actual[j] as i64).sum();
            equations.push(Equation { ids, sum });
        };
        if p.axes & 1 != 0 {
            for i in 0..r {
                add(start + i * c, 1, c)
            }
        }
        if p.axes & 2 != 0 {
            for j in 0..c {
                add(start + j, c, r)
            }
        }
    }
    if positions.len() != data.len() || actual.len() == positions.len() {
        return Err(INVALID);
    }
    if actual.len() > MAX_IDS {
        return Err(LIMIT);
    }
    choose(p, equations, &actual, &positions)
}

/// # Safety
/// Disjoint i32 buffers: six config words (n, tables, axes, t, z, min),
/// two dimensions per table, n counts, n IDs, n output flags, one status.
#[no_mangle]
pub unsafe extern "C" fn ts_linked_v1(
    cfg: *const i32,
    dims: *const i32,
    data: *const i32,
    ids: *const i32,
    out: *mut i32,
    status: *mut i32,
) {
    if status.is_null() {
        return;
    }
    *status = INVALID;
    if cfg.is_null() || dims.is_null() || data.is_null() || ids.is_null() || out.is_null() {
        return;
    }
    *status = std::panic::catch_unwind(|| -> Result<()> {
        let [n, tables, axes, t, z, min] = *(cfg as *const [i32; 6]);
        let (_, p, _) = parse([1, 1, 1, axes, t, z, min, 0])?;
        if n < 2 || tables < 2 || tables > n || axes == 0 {
            return Err(INVALID);
        }
        let n = n as usize;
        if n > MAX_ENTRIES {
            return Err(LIMIT);
        }
        let result = linked(
            &p,
            std::slice::from_raw_parts(dims, 2 * tables as usize),
            std::slice::from_raw_parts(data, n),
            std::slice::from_raw_parts(ids, n),
        )?;
        std::ptr::copy_nonoverlapping(result.as_ptr(), out, n);
        Ok(())
    })
    .unwrap_or(Err(4))
    .err()
    .unwrap_or(0);
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn subtraction_across_two_releases_fixes_a_primary() {
        let (_, p, _) = parse([1, 1, 1, 1, 2, 1, 2, 0]).unwrap();
        assert_eq!(
            linked(&p, &[1, 3, 1, 2], &[2, 1, 2, 1, 2], &[1, 2, 3, 2, 3]),
            Err(UNSAFE)
        );
    }
    #[test]
    fn shared_count_is_always_hidden_together() {
        let (_, p, _) = parse([1, 1, 1, 1, 2, 1, 2, 0]).unwrap();
        for x in 0..=2 {
            assert_eq!(
                linked(&p, &[1, 2, 1, 2], &[x, 6 - x, x, 8 - x], &[1, 2, 1, 3]),
                Ok(vec![1; 4])
            );
        }
    }
    #[test]
    fn limits_and_invalid_links_never_write_partial_buffers() {
        for (values, ids, expected) in [
            ([2, 1, 2, 1], [1, 1, 1, 2], INVALID),
            ([2, 1, 1, 1], [1, 2, 1, 3], INVALID),
            ([2, 1, 2, 1], [1, 2, 3, 4], INVALID),
            ([2, 1000000, 2, 1000000], [1, 2, 1, 3], LIMIT),
        ] {
            let mut dst = [-1; 4];
            let mut status = -1;
            unsafe {
                ts_linked_v1(
                    [4, 2, 1, 2, 1, 2].as_ptr(),
                    [1, 2, 1, 2].as_ptr(),
                    values.as_ptr(),
                    ids.as_ptr(),
                    dst.as_mut_ptr(),
                    &mut status,
                )
            };
            assert_eq!(status, expected);
            assert_eq!(dst, [-1; 4]);
        }
    }
}
