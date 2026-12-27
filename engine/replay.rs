//! Test what a reader who knows the selection rule could infer.
//! For given margins a public output determines the hidden sum. Dependencies
//! on earlier groups strictly decrease (number of gaps, sum, positions).
//! Only a completion that reaches THIS mask may count as a witness.
use super::{
    next,
    search::{rank, tick},
    BTreeMap, BTreeSet, Mask, Policy, Result, ATTEMPTS, LIMIT, MAX, WORK,
};
type Cache = BTreeMap<(usize, Vec<i64>), bool>;
fn reaches(
    p: &Policy,
    x: &[i64],
    target: &[usize],
    work: &mut usize,
    depth: usize,
    cache: &mut Cache,
) -> Result<bool> {
    let mut after = None;
    for _ in 0..ATTEMPTS {
        let key = next(p, x, after.as_ref(), work)?;
        if key.2 == target {
            return Ok(true);
        }
        if key >= rank(x, target) {
            return Err(4);
        }
        if verify(p, x, &key.2, work, depth + 1, cache)? {
            return Ok(false);
        }
        after = Some(key)
    }
    Err(LIMIT)
}
struct Replay<'a> {
    p: &'a Policy,
    mask: &'a [usize],
    x: Vec<i64>,
    rem: Vec<i64>,
    deg: Vec<usize>,
    seen: Vec<BTreeSet<i64>>,
}
impl Replay<'_> {
    fn visit(
        &mut self,
        pos: usize,
        work: &mut usize,
        depth: usize,
        cache: &mut Cache,
    ) -> Result<bool> {
        tick(work)?;
        if pos == self.mask.len() {
            if reaches(self.p, &self.x, self.mask, work, depth, cache)? {
                for (i, &k) in self.mask.iter().enumerate() {
                    self.seen[i].insert(self.x[k]);
                }
                return Ok(self.seen.iter().all(|s| s.len() > self.p.width as usize));
            }
            return Ok(false);
        }
        let k = self.mask[pos];
        let (a, b) = self.p.ends(k);
        let keys: Vec<_> = [a, b].into_iter().filter(|&v| self.p.public(v)).collect();
        let high = keys.iter().map(|&v| self.rem[v]).min().unwrap().min(MAX);
        let mut low = 0;
        for &v in &keys {
            low = low.max(self.rem[v] - (self.deg[v] - 1) as i64 * MAX)
        }
        for value in low..=high {
            for &v in &keys {
                self.rem[v] -= value;
                self.deg[v] -= 1;
            }
            self.x[k] = value;
            if self.visit(pos + 1, work, depth, cache)? {
                return Ok(true);
            }
            for &v in &keys {
                self.rem[v] += value;
                self.deg[v] += 1;
            }
        }
        Ok(false)
    }
}
fn verify(
    p: &Policy,
    x: &[i64],
    mask: &[usize],
    work: &mut usize,
    depth: usize,
    cache: &mut Cache,
) -> Result<bool> {
    if mask.is_empty() {
        return Ok(true);
    }
    if depth > if x.len() <= 9 { 40 } else { 8 } {
        return Err(LIMIT);
    }
    let mut public = x.to_vec();
    let mut rem = vec![0; p.nodes()];
    let mut deg = vec![0; p.nodes()];
    for &k in mask {
        public[k] = -1;
        let (a, b) = p.ends(k);
        for v in [a, b] {
            rem[v] += x[k];
            deg[v] += 1;
        }
    }
    public.extend_from_slice(&rem);
    let key = (depth, public);
    if let Some(&ok) = cache.get(&key) {
        return Ok(ok);
    }
    let mut replay = Replay {
        p,
        mask,
        x: x.to_vec(),
        rem,
        deg,
        seen: vec![BTreeSet::new(); mask.len()],
    };
    let ok = replay.visit(0, work, depth, cache)?;
    if cache.len() >= 10000 {
        return Err(LIMIT);
    }
    cache.insert(key, ok);
    Ok(ok)
}
pub(super) fn exact(p: &Policy, x: &[i64]) -> Result<Mask> {
    let mut after = None;
    for _ in 0..ATTEMPTS {
        // Fresh budgets per candidate so every witness can reproduce its checks.
        // Exhaustion always aborts, never skips to a different pattern.
        let key = next(p, x, after.as_ref(), &mut { WORK })?;
        if verify(p, x, &key.2, &mut { WORK }, 0, &mut Cache::new())? {
            return Ok(key.2);
        }
        after = Some(key);
    }
    Err(LIMIT)
}
