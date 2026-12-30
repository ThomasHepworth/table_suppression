//! Large grids. Only return masks for which both optimality and the
//! alternatives visible to a reader have been established.
use super::{exact, flow, Mask, Policy, Result, LIMIT};

pub(super) fn line_proof(p: &Policy, values: &[i64], mask: &[usize]) -> Option<bool> {
    if !((p.axes == 1 && p.rows == 1) || (p.axes == 2 && p.cols == 1)) || mask.is_empty() {
        return None;
    }
    // The hidden sum is fixed. After subtracting the common lower
    // bound, each primary can take values from max(0,S-(n-1)b) to
    // min(S,b). Every such completion keeps precisely this mask.
    let floor = i64::from(!p.zero);
    let b = p.threshold - floor;
    let sum: i64 = mask.iter().map(|&j| values[j] - floor).sum();
    let low = (sum - (mask.len() as i64 - 1) * b).max(0);
    if sum.min(b) - low >= p.width {
        return Some(true);
    }

    let n = mask.len() as i64;
    if values.len() > 64 || !p.zero || p.width != 1 || n < 3 {
        return None;
    }
    let first_visible = || {
        values
            .iter()
            .enumerate()
            .filter(|(i, _)| mask.binary_search(i).is_err())
            .map(|(i, &v)| (v, i))
            .min()
            .unwrap_or((i64::MAX, 0))
    };

    // At the maximum primary sum nt, any different completion has k < n
    // primaries. With k >= 2 and positive primary sum, they release alone
    // since their sum is strictly below kt. With a single primary v, its
    // sum with the cheapest partner is <= v + (nt-v)/(n-1) < 2t.
    // For k zeros, the cheapest partner costs <= nt/(n-k) < (k+1)t
    // if k < n-1. All these earlier releases pass the interval test above.
    //
    // That leaves all t versus n-1 zeros and a single nt. The latter
    // changes every cell and reaches this mask iff nt can win the tie.
    if sum == n * b && b > 0 && sum <= super::MAX {
        return Some((sum, mask[0]) < first_visible());
    }

    // Try moving a single complementary value across a run of equal
    // threshold counts. Each permutation first rejects the primary-only
    // pattern by the argument above. The complement must beat every
    // visible alternative, even when placed last.
    let extra = sum - (n - 1) * b;
    if n >= 4
        && extra > b
        && extra < (n - 1) * b
        && (n - 1) * b <= super::MAX
        && (extra, mask[mask.len() - 1]) < first_visible()
    {
        return Some(true);
    }
    None
}

// When only one direction has public totals, each line is a separate
// release. Their feasible inputs form a Cartesian product, and the costs
// add. Keep each line in its original order for deterministic ties.
pub(super) fn lines(p: &Policy, x: &[i64]) -> Result<Mask> {
    let (count, len, step) = if p.axes == 1 {
        (p.rows, p.cols, 1)
    } else {
        (p.cols, p.rows, p.cols)
    };
    let line = Policy {
        rows: 1,
        cols: len,
        axes: 1,
        ..*p
    };
    let mut mask = Vec::new();
    let mut values = Vec::with_capacity(len);
    for i in 0..count {
        let offset = if p.axes == 1 { i * len } else { i };
        let index = |j: usize| offset + step * j;
        values.clear();
        values.extend((0..len).map(|j| x[index(j)]));
        let primary: Mask = (0..len).filter(|&j| p.primary(values[j])).collect();
        if primary.is_empty() {
            continue;
        }
        let gaps = if line_proof(&line, &values, &primary) == Some(true) {
            primary
        } else if len <= 64 {
            exact(&line, &values)?
        } else {
            return Err(LIMIT);
        };
        mask.extend(gaps.into_iter().map(index));
    }
    mask.sort_unstable();
    Ok(mask)
}

// One hidden count is fixed by subtraction. A hidden sum of zero fixes
// every term to zero. Each such margin must have at least one extra gap.
pub(super) fn both(p: &Policy, x: &[i64], mut mask: Mask) -> Result<Mask> {
    let mut counts = vec![0; p.nodes()];
    let mut sums = vec![0i64; p.nodes()];
    for &k in &mask {
        let (a, b) = p.ends(k);
        for v in [a, b] {
            counts[v] += 1;
            sums[v] += x[k];
        }
    }
    let forced = |v: &usize| counts[*v] == 1 || (counts[*v] > 0 && sums[*v] == 0);
    let rows: Vec<_> = (0..p.rows).filter(forced).collect();
    let cols: Vec<_> = (p.rows + 1..p.nodes() - 1).filter(forced).collect();

    // Each disjoint set of forced margins gives a lower bound on
    // (extra gaps, sum, positions). Any solution must satisfy both, so
    // take the larger bound. Release only if that very pattern works.
    let mut row_bound = Vec::new();
    let mut col_bound = Vec::new();
    for i in rows {
        row_bound.push(
            (i * p.cols..(i + 1) * p.cols)
                .filter(|&k| !p.primary(x[k]))
                .min_by_key(|&k| (x[k], k))
                .ok_or(LIMIT)?,
        );
    }
    for v in cols {
        let j = v - p.rows - 1;
        col_bound.push(
            (j..x.len())
                .step_by(p.cols)
                .filter(|&k| !p.primary(x[k]))
                .min_by_key(|&k| (x[k], k))
                .ok_or(LIMIT)?,
        );
    }
    let rank = |m: &[usize]| super::search::rank(x, m);
    mask.extend(rank(&row_bound).max(rank(&col_bound)).2);
    mask.sort_unstable();

    // Limit the size of repeated residual-graph searches. This bound depends
    // only on public dimensions, the mask and policy, never on private counts.
    let n = mask.len() as u64;
    if n * (p.nodes() as u64 + 2 * n) * (p.width as u64 + 1) > 50_000_000 {
        return Err(LIMIT);
    }
    // In every witness, extras are forced and cheapest in disjoint
    // margins along one axis. Hence this same bound is attained again.
    if flow::ranges(p, x, &mask, true) || flow::ranges(p, x, &mask, false) {
        Ok(mask)
    } else {
        Err(LIMIT)
    }
}
