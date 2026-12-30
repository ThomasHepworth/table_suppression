//! Independent predictions for two families of count tables. Only the last
//! comparison in each case needs the implementation under test.
use super::{check, run, witnesses, Grid, Rules, BOTH, UNSAFE, X};
use std::collections::{BTreeMap, BTreeSet};

// With one primary and both margins known, four is the lower bound.
// Four gaps must form a rectangle. Try every opposite corner directly.
fn rectangles<const R: usize, const C: usize>() -> usize {
    let mut cases = 0;
    for a in 0..R {
        for b in 0..C {
            for (flat, min) in [(true, 2), (false, 2), (false, 3)] {
                let mut input: Grid<R, C> = std::array::from_fn(|i| {
                    std::array::from_fn(|j| {
                        if flat {
                            8
                        } else {
                            5 + ((19 * i + 7 * j + 3 * i * j + 5 * a + b) % 32) as i32
                        }
                    })
                });
                input[a][b] = 3 - min;
                let mut candidates = vec![];
                for i in 0..R {
                    for j in 0..C {
                        if i != a && j != b {
                            let mut corners = [(a, b), (a, j), (i, b), (i, j)];
                            corners.sort();
                            let sum: i32 = corners.iter().map(|&(r, c)| input[r][c]).sum();
                            candidates.push((sum, corners, i, j));
                        }
                    }
                }
                let (_, corners, i, j) = candidates.into_iter().min().unwrap();
                let mut expected = input;
                for (r, c) in corners {
                    expected[r][c] = X;
                }
                // Raising the primary and the opposite corner by d and
                // lowering the other two preserves the winner's cost.
                // Any competing rectangle shares at most one decreased
                // corner, so it cannot get cheaper. No new primary appears.
                let mut alternatives = vec![];
                for d in 0..min {
                    let mut y = input;
                    y[a][b] += d;
                    y[i][j] += d;
                    y[a][j] -= d;
                    y[i][b] -= d;
                    alternatives.push(y);
                }
                witnesses(Rules { min, ..BOTH }, &alternatives, expected);
                cases += 1;
            }
        }
    }
    cases
}

#[test]
fn every_primary_position_including_the_exact_size_limit() {
    let n = rectangles::<2, 2>()
        + rectangles::<3, 3>()
        + rectangles::<4, 4>()
        + rectangles::<5, 5>()
        + rectangles::<6, 6>()
        + rectangles::<7, 7>()
        + rectangles::<8, 8>()
        + rectangles::<2, 7>()
        + rectangles::<7, 2>()
        + rectangles::<3, 6>()
        + rectangles::<6, 3>()
        + rectangles::<4, 7>()
        + rectangles::<7, 4>();
    assert_eq!(n, 969);
    println!("{n} minimum rectangles with explicit alternative tables");
}

// Given both margins of a two-row table, the top row determines the bottom
// row. A public count also gives away its partner. Thus a legal mask hides
// complete columns. There is no flow algorithm or recursive replay here.
fn all_splits<const C: usize>(totals: [i32; C], first: i32) -> Vec<Grid<2, C>> {
    fn fill<const C: usize>(
        out: &mut Vec<Grid<2, C>>,
        totals: &[i32; C],
        mut grid: Grid<2, C>,
        col: usize,
        left: i32,
    ) {
        if col == C {
            if left == 0 {
                out.push(grid);
            }
            return;
        }
        for top in 0..=totals[col].min(left) {
            grid[0][col] = top;
            grid[1][col] = totals[col] - top;
            fill(out, totals, grid, col + 1, left - top);
        }
    }
    let mut out = Vec::new();
    fill(&mut out, &totals, [[0; C]; 2], 0, first);
    out
}

fn two_rows<const C: usize>(totals: [i32; C], first: i32) -> usize {
    let grids = all_splits(totals, first);
    assert!(!grids.is_empty());
    // Each hidden column costs two cells and its known column total.
    let mut choices = vec![];
    for subset in 0..(1 << C) {
        let cols: Vec<_> = (0..C).filter(|j| subset & (1 << j) != 0).collect();
        let sum: i32 = cols.iter().map(|&j| totals[j]).sum();
        choices.push((cols.len(), sum, cols));
    }
    choices.sort();
    let mut tested = 0;
    for (threshold, zero, min) in [
        (2, true, 2),
        (2, true, 3),
        (2, false, 2),
        (1, true, 2),
        (4, true, 2),
    ] {
        let rules = Rules {
            threshold,
            zero,
            min,
            ..BOTH
        };
        let mut expected = vec![Err(UNSAFE); grids.len()];
        for (_, _, cols) in &choices {
            let mut groups = BTreeMap::<_, Vec<usize>>::new();
            for (id, &input) in grids.iter().enumerate() {
                if expected[id].is_ok() {
                    continue;
                }
                let mut public = input;
                for &j in cols {
                    public[0][j] = X;
                    public[1][j] = X;
                }
                if public
                    .iter()
                    .flatten()
                    .any(|&v| v >= 0 && v <= threshold && (zero || v != 0))
                {
                    continue;
                }
                groups.entry(public).or_default().push(id);
            }
            // Earlier releases have already claimed their inputs. Count
            // distinct possibilities in each remaining public group.
            for (public, ids) in groups {
                let possible = cols.iter().all(|&j| {
                    let values: BTreeSet<_> = ids.iter().map(|&id| grids[id][0][j]).collect();
                    values.len() >= min as usize
                });
                if possible {
                    for id in ids {
                        expected[id] = Ok(public);
                    }
                }
            }
        }
        for (&input, result) in grids.iter().zip(expected) {
            match result {
                Ok(public) => check(rules, input, public),
                Err(err) => assert_eq!(run(rules, input), Err(err), "{rules:?} input {input:?}"),
            }
            tested += 1;
        }
    }
    tested
}

#[test]
fn complete_observer_groups_with_fixed_margins() {
    let cases = two_rows([1, 6, 6], 6)
        + two_rows([10, 3, 4], 8)
        + two_rows([33, 14, 9], 10)
        + two_rows([1, 4, 6, 7], 8)
        + two_rows([4, 2, 9, 6], 9)
        + two_rows([4, 4, 4, 4], 8)
        + two_rows([2, 4, 5, 6, 7], 7);
    assert_eq!(cases, 2885);
    println!("{cases} input/policy combinations across seven sets of margins");
}

// One primary on every diagonal position means at least N other gaps.
// At that bound the extras must be a permutation, with no fixed point.
// Enumerate permutations independently of the branch-and-bound search.
fn diagonal<const N: usize>() {
    fn assign<const N: usize>(
        grid: &Grid<N, N>,
        row: usize,
        choice: &mut [usize; N],
        best: &mut Option<(i32, [usize; N])>,
    ) {
        if row == N {
            let sum = (0..N).map(|i| grid[i][choice[i]]).sum();
            let candidate = (sum, *choice);
            if best.as_ref().map_or(true, |b| candidate < *b) {
                *best = Some(candidate);
            }
            return;
        }
        for j in 0..N {
            if row != j && !choice[..row].contains(&j) {
                choice[row] = j;
                assign(grid, row + 1, choice, best);
            }
        }
    }
    for flat in [true, false] {
        let input: Grid<N, N> = std::array::from_fn(|i| {
            std::array::from_fn(|j| {
                if i == j {
                    1
                } else if flat {
                    9
                } else {
                    5 + ((i * 9 + 23 * j + i * j * 11) % 14) as i32
                }
            })
        });
        let mut best = None;
        assign(&input, 0, &mut [0; N], &mut best);
        let (_, perm) = best.unwrap();
        let mut expected = input;
        let mut alternate = input;
        for (i, j) in perm.into_iter().enumerate() {
            expected[i][i] = X;
            expected[i][j] = X;
            // Each competitor pays the same diagonal increase but cannot
            // benefit from more discounts than this permutation does.
            alternate[i][i] += 1;
            alternate[i][j] -= 1;
        }
        witnesses(BOTH, &[input, alternate], expected);
    }
}

#[test]
fn diagonal_primaries_with_tied_and_unequal_costs() {
    diagonal::<3>();
    diagonal::<4>();
    diagonal::<5>();
    diagonal::<6>();
    diagonal::<7>();
    diagonal::<8>();
}
