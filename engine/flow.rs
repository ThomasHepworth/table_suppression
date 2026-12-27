//! A change on one hidden edge needs a balancing flow through the others.
use super::{BTreeMap, Policy, VecDeque, MAX};
pub(super) struct Network<'a> {
    p: &'a Policy,
    x: &'a [i64],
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
        Self { p, x, adj }
    }
    fn change(&self, k: usize, dir: i64, limit: i64) -> i64 {
        let (a, b) = self.p.ends(k);
        let (s, t) = if dir == 1 { (b, a) } else { (a, b) };
        let cap = limit.min(if dir > 0 { MAX - self.x[k] } else { self.x[k] });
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
                    let room = if sign > 0 { MAX - value } else { value };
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
        sent
    }
    pub(super) fn varies(&self, k: usize) -> bool {
        let down = self.change(k, -1, self.p.width);
        down + self.change(k, 1, self.p.width - down) >= self.p.width
    }
}
