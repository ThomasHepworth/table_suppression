//! A change on one hidden edge needs a balancing flow through the others.
use super::{BTreeMap, Policy, VecDeque, MAX};
pub(super) struct Network<'a> {
    p: &'a Policy,
    x: &'a [i64],
    upper: Option<&'a [i64]>,
    adj: Vec<Vec<(usize, usize, i64)>>,
}
impl<'a> Network<'a> {
    pub(super) fn new(p: &'a Policy, x: &'a [i64], m: &[usize]) -> Self {
        let mut adj = vec![vec![]; p.nodes()];
        for &k in m {
            let (a, b) = p.ends(k);
            adj[a].push((b, k, 1));
            adj[b].push((a, k, -1));
        }
        Self {
            p,
            x,
            adj,
            upper: None,
        }
    }
    fn ceiling(&self, k: usize) -> i64 {
        self.upper.map_or(MAX, |bounds| bounds[k])
    }
    pub(super) fn change(&self, k: usize, dir: i64, limit: i64) -> (i64, BTreeMap<usize, i64>) {
        let (a, b) = self.p.ends(k);
        let (s, t) = if dir == 1 { (b, a) } else { (a, b) };
        let cap = limit.min(if dir > 0 {
            self.ceiling(k) - self.x[k]
        } else {
            self.x[k]
        });
        let mut delta = BTreeMap::<usize, i64>::new();
        let mut sent = 0;
        while sent < cap {
            let mut prev = vec![None; self.p.nodes()];
            let mut q = VecDeque::from([s]);
            'bfs: while let Some(v) = q.pop_front() {
                for &(u, e, sign) in &self.adj[v] {
                    if e == k || u == s || prev[u].is_some() {
                        continue;
                    }
                    let value = self.x[e] + delta.get(&e).copied().unwrap_or(0);
                    let room = if sign > 0 {
                        self.ceiling(e) - value
                    } else {
                        value
                    };
                    if room > 0 {
                        prev[u] = Some((v, e, sign, room));
                        if u == t {
                            break 'bfs;
                        }
                        q.push_back(u)
                    }
                }
            }
            if prev[t].is_none() {
                break;
            }
            let mut amount = cap - sent;
            let mut v = t;
            while v != s {
                let (u, _, _, room) = prev[v].unwrap();
                amount = amount.min(room);
                v = u
            }
            // Spend the capacity on every arc before finding another path.
            v = t;
            while v != s {
                let (u, e, sign, _) = prev[v].unwrap();
                *delta.entry(e).or_default() += sign * amount;
                v = u
            }
            sent += amount;
        }
        (sent, delta)
    }
    pub(super) fn varies(&self, k: usize) -> bool {
        let down = self.change(k, -1, self.p.width).0;
        down + self.change(k, 1, self.p.width - down).0 >= self.p.width
    }
}

// A set of public bounds under which every assignment selects this mask
// first. All gaps can be primary. In a row with two gaps and sum < 2(t+1)
// at least one must be primary. Allow a complementary count too, provided
// it beats every visible partner in that row (including position ties).
// Thus any extras are necessary and cheapest in disjoint rows. Never
// combine expansions from different directions in the same proof.
pub(super) fn ranges(p: &Policy, x: &[i64], mask: &[usize], by_row: bool) -> bool {
    let floor = i64::from(!p.zero);
    let mut upper = vec![p.threshold - floor; x.len()];
    let mut groups = vec![Vec::new(); if by_row { p.rows } else { p.cols }];
    for &k in mask {
        groups[if by_row { k / p.cols } else { k % p.cols }].push(k);
    }
    for (i, gaps) in groups.iter().enumerate() {
        // A line with several primary zeros must take a partner.
        // At sum t+1, any non-primary is the sole positive value,
        // hence it is forced even with three or more gaps. Bound its
        // position by the same visible tie winner as for a pair.
        let sum: i64 = gaps.iter().map(|&k| x[k]).sum();
        let pair = gaps.len() == 2 && sum < 2 * (p.threshold + 1);
        let zeros = p.zero && gaps.len() > 2 && sum == p.threshold + 1;
        if !pair && !zeros {
            continue;
        }
        let (offset, step, len) = if by_row {
            (i * p.cols, 1, p.cols)
        } else {
            (i, p.cols, p.rows)
        };
        let (value, pos) = (0..len)
            .map(|j| offset + j * step)
            .filter(|k| !gaps.contains(k))
            .map(|k| (x[k], k))
            .min()
            .unwrap_or((MAX, usize::MAX));
        for &k in gaps {
            upper[k] = upper[k].max(value - i64::from(k > pos) - floor);
        }
    }
    // Bring each overfull edge within bounds by sending its excess
    // around cycles. All adjustments preserve the public margins.
    let mut y = x.to_vec();
    for &k in mask {
        y[k] -= floor;
        if y[k] < 0 {
            return false;
        }
    }
    for &k in mask {
        if y[k] > upper[k] {
            let excess = y[k] - upper[k];
            let mut net = Network::new(p, &y, mask);
            net.upper = Some(&upper);
            let (sent, delta) = net.change(k, -1, excess);
            if sent != excess {
                return false;
            }
            y[k] -= sent;
            for (edge, amount) in delta {
                y[edge] += amount;
            }
        }
    }
    let mut net = Network::new(p, &y, mask);
    net.upper = Some(&upper);
    mask.iter().all(|&k| net.varies(k))
}
