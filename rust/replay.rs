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
    if let Some(ok) = super::large::line_proof(p, x, mask) {
        return Ok(ok);
    }
    if mask.is_empty() {
        return Ok(true);
    }
    // With just one equation, ties can lead through a long sequence of
    // cheaper partners. Keep the same total work budget for the sequence.
    let max_depth = if x.len() <= 9 {
        40
    } else if (p.axes == 1 && p.rows == 1) || (p.axes == 2 && p.cols == 1) {
        16
    } else {
        8
    };
    if depth > max_depth {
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

// A sufficient proof for the first candidate. Try moving all primary
// counts together, offset by their neighbours. The opposite corner of a
// four-cell rectangle moves with the primary. Require exact balance on
// every public margin, otherwise leave this pattern to general replay.
fn direct(p: &Policy, x: &[i64], mask: &[usize], work: &mut usize) -> Result<bool> {
    if mask.is_empty() || !p.zero || p.threshold < p.width {
        return Ok(false);
    }
    let mut touched = vec![false; p.nodes()];
    for &k in mask {
        if p.primary(x[k]) {
            let (a, b) = p.ends(k);
            touched[a] = true;
            touched[b] = true;
        }
    }
    let mut balance = vec![0; p.nodes()];
    let mut steps = Vec::with_capacity(mask.len());
    let (mut low, mut high) = (-MAX, MAX);
    for &k in mask {
        let (a, b) = p.ends(k);
        let v = x[k];
        // Preserve both the primary set and the bounds on integer counts.
        let (sign, lo, hi) = if p.primary(v) {
            (1, -v, p.threshold - v)
        } else if touched[a] || touched[b] {
            (-1, v - MAX, v - p.threshold - 1)
        } else {
            (1, p.threshold + 1 - v, MAX - v)
        };
        low = low.max(lo);
        high = high.min(hi);
        balance[a] += sign;
        balance[b] += sign;
        steps.push((k, sign));
    }
    if high - low < p.width
        || balance
            .iter()
            .enumerate()
            .any(|(v, &d)| p.public(v) && d != 0)
    {
        return Ok(false);
    }
    // The same primary set, directions and interval endpoint produce the
    // same family from any member. Each gap changes on every step. Verify
    // that each member really would select this mask as its first choice.
    let mut y = x.to_vec();
    for shift in high - p.width..=high {
        for &(k, sign) in &steps {
            y[k] = x[k] + sign * shift;
        }
        if next(p, &y, None, work)?.2 != mask {
            return Ok(false);
        }
    }
    Ok(true)
}

pub(super) fn exact(p: &Policy, x: &[i64]) -> Result<Mask> {
    let mut after = None;
    for _ in 0..ATTEMPTS {
        let mut planning = WORK;
        let key = next(p, x, after.as_ref(), &mut planning)?;
        if after.is_none() && planning >= WORK / 2 {
            // Give the proof a fixed share of spare planning work. Each
            // successful witness then also needs at most half the budget
            // to choose its mask, and can repeat the identical proof.
            // An inconclusive attempt leaves full verification untouched.
            match direct(p, x, &key.2, &mut { WORK / 2 }) {
                Ok(true) => return Ok(key.2),
                Ok(false) | Err(LIMIT) => {}
                Err(e) => return Err(e),
            }
        }
        if verify(p, x, &key.2, &mut { WORK }, 0, &mut Cache::new())? {
            return Ok(key.2);
        }
        after = Some(key);
    }
    Err(LIMIT)
}
