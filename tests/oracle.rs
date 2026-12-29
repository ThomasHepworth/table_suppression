// Enumerate all inputs with the same published margins. Assign groups in
// score order without using the production flow, search or replay code.
use super::{exact, Mask, Policy, UNSAFE};
use std::collections::{BTreeMap, BTreeSet};
type Rows = Vec<Vec<i64>>;
fn enumerate(total: i64, n: usize, x: &mut Vec<i64>, f: &mut impl FnMut(&[i64])) {
    if n == 1 {
        x.push(total);
        f(x);
        x.pop();
        return;
    }
    for v in 0..=total {
        x.push(v);
        enumerate(total - v, n - 1, x, f);
        x.pop();
    }
}
fn enough(xs: &Rows, ids: &[usize], mask: &[usize], min: usize) -> bool {
    mask.iter()
        .all(|&k| ids.iter().map(|&i| xs[i][k]).collect::<BTreeSet<_>>().len() >= min)
}
#[test]
#[ignore = "expensive: enumerate all feasible releases and observer groups"]
fn observer() {
    let (mut cases, mut masks, mut released) = (0, 0, 0);
    for (r, c, axes, top) in [
        (1, 4, 1, 12),
        (1, 5, 1, 11),
        (4, 1, 2, 12),
        (2, 2, 1, 9),
        (2, 2, 2, 9),
        (2, 2, 3, 12),
        (2, 3, 3, 10),
        (3, 2, 3, 9),
        (3, 3, 3, 6),
    ] {
        let mut classes: BTreeMap<Vec<i64>, Rows> = BTreeMap::new();
        for total in 0..=top {
            enumerate(total, r * c, &mut vec![], &mut |x| {
                let mut m = vec![];
                if axes & 1 != 0 {
                    for row in x.chunks(c) {
                        m.push(row.iter().sum())
                    }
                }
                if axes & 2 != 0 {
                    for j in 0..c {
                        m.push((0..r).map(|i| x[i * c + j]).sum())
                    }
                }
                classes.entry(m).or_default().push(x.to_vec());
            });
        }
        for (t, z, min) in [
            (2, true, 2),
            (2, true, 3),
            (2, false, 3),
            (0, true, 2),
            (1, true, 2),
            (3, true, 4),
            (1, false, 2),
        ] {
            // Extra five-cell family covers four twos plus a 3 under
            // the default policy, including every ordering of the tie.
            if (r, c) == (1, 5) && (t, z, min) != (2, true, 2) {
                continue;
            }
            let p = Policy {
                rows: r,
                cols: c,
                axes,
                threshold: t,
                zero: z,
                width: min as i64 - 1,
            };
            for xs in classes.values() {
                let mut all = BTreeMap::new();
                let mut obs = BTreeMap::new();
                for (i, x) in xs.iter().enumerate() {
                    let labels = x.iter().enumerate().fold(0usize, |bits, (k, &v)| {
                        bits | (((v <= t && (z || v != 0)) as usize) << k)
                    });
                    for bits in 0..(1usize << x.len()) {
                        if bits & labels != labels {
                            continue;
                        }
                        masks += 1;
                        let m: Mask = (0..x.len()).filter(|&k| bits >> k & 1 == 1).collect();
                        let mut public = x.clone();
                        for &k in &m {
                            public[k] = -1
                        }
                        let sum = m.iter().map(|&k| x[k]).sum::<i64>();
                        all.entry((m.len(), sum, m, public))
                            .or_insert_with(Vec::new)
                            .push(i);
                    }
                }
                let mut wanted = vec![Err(UNSAFE); xs.len()];
                for ((_, _, m, _), mut ids) in all {
                    ids.retain(|&i| wanted[i].is_err());
                    if enough(xs, &ids, &m, min) {
                        for i in ids {
                            wanted[i] = Ok(m.clone())
                        }
                    }
                }
                for (i, x) in xs.iter().enumerate() {
                    cases += 1;
                    // Keep the full-search comparison. Separately exercise
                    // the production shortcut against the very same oracle.
                    if axes == 3 {
                        let mandatory = (0..x.len()).filter(|&j| p.primary(x[j])).collect();
                        if let Ok(m) = super::large::both(&p, x, mandatory) {
                            assert_eq!(
                                Ok(m),
                                wanted[i],
                                "joint proof x={x:?} t={t} zero={z} min={min}"
                            );
                        }
                    }
                    let actual = exact(&p, x);
                    assert_eq!(
                        actual, wanted[i],
                        "x={x:?} axes={axes} t={t} zero={z} min={min}"
                    );
                    if let Ok(m) = actual {
                        released += 1;
                        let mut public = x.clone();
                        for &k in &m {
                            public[k] = -1
                        }
                        obs.entry((m, public)).or_insert_with(Vec::new).push(i);
                    }
                }
                for ((m, _), ids) in obs {
                    assert!(enough(xs, &ids, &m, min))
                }
            }
        }
    }
    println!("inputs {cases}, mask checks {masks}, releases {released}");
}
