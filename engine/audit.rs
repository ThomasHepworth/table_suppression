//! Arithmetic bounds for an externally supplied mask. These deliberately
//! ignore how gaps were selected. Selection replay is a separate check.
use super::{flow::Network, parse, Policy, Result, INVALID, LIMIT, MAX};

fn bounds(p: &Policy, x: &[i64], hidden: &[i32]) -> Result<Vec<i32>> {
    let mask: Vec<_> = (0..x.len()).filter(|&k| hidden[k] == 1).collect();
    let mut out = Vec::with_capacity(2 * x.len());
    for &value in x {
        out.extend([value as i32; 2]);
    }
    if p.axes != 3 {
        // No equations, or disjoint lines. Everything remaining on
        // the line can be distributed arbitrarily up to the count cap.
        let mut sums = vec![0i64; p.nodes()];
        let mut counts = vec![0i64; p.nodes()];
        let line = |k| {
            if p.axes == 1 {
                p.ends(k).0
            } else {
                p.ends(k).1
            }
        };
        for &k in &mask {
            sums[line(k)] += x[k];
            counts[line(k)] += 1;
        }
        for k in mask {
            let i = line(k);
            let (lo, hi) = if p.axes == 0 {
                (0, MAX)
            } else {
                ((sums[i] - (counts[i] - 1) * MAX).max(0), sums[i].min(MAX))
            };
            out[2 * k] = lo as i32;
            out[2 * k + 1] = hi as i32;
        }
    } else {
        // The integral residual network gives the attainable endpoints.
        // Guard repeated full max-flow calls before writing any output.
        if mask.len() > 2048 || mask.len().saturating_mul(p.nodes()) > 4_000_000 {
            return Err(LIMIT);
        }
        let net = Network::new(p, x, &mask);
        for k in mask {
            out[2 * k] = (x[k] - net.change(k, -1, MAX).0) as i32;
            out[2 * k + 1] = (x[k] + net.change(k, 1, MAX).0) as i32;
        }
    }
    Ok(out)
}

/// # Safety
/// Provide disjoint i32 buffers of lengths 8, n, n, 2*n and 1. On errors
/// only status is written. Endpoints are interleaved in row-major order.
#[no_mangle]
pub unsafe extern "C" fn ts_audit_v1(
    config: *const i32,
    data: *const i32,
    mask: *const i32,
    out: *mut i32,
    status: *mut i32,
) {
    if status.is_null() {
        return;
    }
    *status = INVALID;
    if config.is_null() || data.is_null() || mask.is_null() || out.is_null() {
        return;
    }
    *status = std::panic::catch_unwind(|| -> Result<()> {
        let (n, p, preview) = parse(*(config as *const [i32; 8]))?;
        let x: Vec<_> = std::slice::from_raw_parts(data, n)
            .iter()
            .map(|&v| v as i64)
            .collect();
        let hidden = std::slice::from_raw_parts(mask, n);
        if preview || x.iter().any(|&v| v < 0) || hidden.iter().any(|&v| v != 0 && v != 1) {
            return Err(INVALID);
        }
        let result = bounds(&p, &x, hidden)?;
        std::ptr::copy_nonoverlapping(result.as_ptr(), out, 2 * n);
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
    fn exhaustive_bounds_match_all_two_by_two_completions() {
        for code in 0..81 {
            let x: Vec<i64> = (0..4).map(|i| code / 3i64.pow(i) % 3).collect();
            for bits in 0..16 {
                let m: Vec<_> = (0..4).map(|i| (bits >> i) & 1).collect();
                let (_, p, _) = parse([4, 2, 2, 3, 2, 1, 2, 0]).unwrap();
                let got = bounds(&p, &x, &m).unwrap();
                let mut expected: Vec<i32> = x.iter().flat_map(|&v| [v as i32; 2]).collect();
                for d in -4..=4 {
                    let y = [x[0] + d, x[1] - d, x[2] - d, x[3] + d];
                    if y.iter()
                        .enumerate()
                        .any(|(i, &v)| v < 0 || (m[i] == 0 && v != x[i]))
                    {
                        continue;
                    }
                    for i in 0..4 {
                        expected[2 * i] = expected[2 * i].min(y[i] as i32);
                        expected[2 * i + 1] = expected[2 * i + 1].max(y[i] as i32);
                    }
                }
                assert_eq!(got, expected);
            }
        }
    }
}
