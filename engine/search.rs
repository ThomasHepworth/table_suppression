//! Branch and bound over patterns, ordered by cell count, sum, then positions.
use super::{flow::Network, Mask, Policy, Rank, Result, LIMIT, UNSAFE};
pub(super) fn rank(x: &[i64], m: &[usize]) -> Rank {
    let mut ids = m.to_vec();
    ids.sort_unstable();
    (ids.len(), ids.iter().map(|&k| x[k]).sum(), ids)
}
pub(super) fn tick(work: &mut usize) -> Result<()> {
    *work = work.checked_sub(1).ok_or(LIMIT)?;
    Ok(())
}
struct Search<'a> {
    p: &'a Policy,
    x: &'a [i64],
    after: Option<&'a Rank>,
    best: Option<Rank>,
}
impl Search<'_> {
    fn visit(&mut self, m: &mut Mask, mut rest: Mask, work: &mut usize) -> Result<()> {
        tick(work)?;
        let mut gaps = vec![0; self.p.nodes()];
        for &k in m.iter() {
            let (a, b) = self.p.ends(k);
            gaps[a] += 1;
            gaps[b] += 1
        }
        let mut need = [0usize; 2];
        let mut choices: Option<Mask> = None;
        for (v, &n) in gaps.iter().enumerate() {
            if n != 1 || !self.p.public(v) {
                continue;
            }
            need[(v > self.p.rows) as usize] += 1;
            let opts: Mask = rest
                .iter()
                .copied()
                .filter(|&k| {
                    let (a, b) = self.p.ends(k);
                    v == a || v == b
                })
                .collect();
            if opts.is_empty() {
                return Ok(());
            }
            if choices.as_ref().map_or(true, |o| opts.len() < o.len()) {
                choices = Some(opts)
            }
        }
        // One cell can cover both a row and a column with a single gap.
        let extra = need[0].max(need[1]);
        if let Some(best) = &self.best {
            if m.len() + extra > best.0 {
                return Ok(());
            }
            if m.len() + extra == best.0 {
                // rest stays sorted by (count, position). Even ignoring the
                // margins, no completion this short can beat this prefix
                // on sum, or on row-major order when the sums tie.
                let optimistic: Mask = m.iter().chain(rest.iter().take(extra)).copied().collect();
                if rank(self.x, &optimistic) >= *best {
                    return Ok(());
                }
            }
        }
        if choices.is_none() {
            let key = rank(self.x, m);
            if self.after.map_or(true, |a| &key > a) {
                let net = Network::new(self.p, self.x, m);
                if m.iter().all(|&k| net.varies(k)) {
                    if self.best.as_ref().map_or(true, |b| &key < b) {
                        self.best = Some(key)
                    }
                    return Ok(());
                }
            }
        }
        if self.best.as_ref().is_some_and(|b| m.len() >= b.0) {
            return Ok(());
        }
        // Each sibling permanently excludes the choices tried before it.
        for k in choices.unwrap_or_else(|| rest.clone()) {
            rest.retain(|&e| k != e);
            m.push(k);
            self.visit(m, rest.clone(), work)?;
            m.pop();
        }
        Ok(())
    }
}
pub(super) fn next(p: &Policy, x: &[i64], after: Option<&Rank>, work: &mut usize) -> Result<Rank> {
    let (mut mask, mut rest): (Mask, Mask) = (0..x.len()).partition(|&k| p.primary(x[k]));
    rest.sort_by_key(|&k| (x[k], k));
    let mut search = Search {
        p,
        x,
        after,
        best: None,
    };
    search.visit(&mut mask, rest, work)?;
    search.best.ok_or(UNSAFE)
}
