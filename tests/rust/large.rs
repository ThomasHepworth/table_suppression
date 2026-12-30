//! Larger count grids checked through the same ABI as the Python package.
//! Each witness has the same published totals, values and hidden positions.
use super::{check, run, witnesses, Grid, Rules, BOTH, COLS, LIMIT, ROWS, X};

fn transpose<const R: usize, const C: usize>(a: Grid<R, C>) -> Grid<C, R> {
    std::array::from_fn(|j| std::array::from_fn(|i| a[i][j]))
}

#[test]
fn quarterly_columns_are_independent_only_when_no_row_totals_are_known() {
    let mut input = [[60; 10]; 14];
    input[1][4] = 1;
    input[5][4] = 7;
    input[7][4] = 7;
    input[8][6] = 1;
    input[9][6] = 1;
    let mut alternate = input;
    alternate[1][4] = 2;
    alternate[5][4] = 6;
    alternate[8][6] = 0;
    alternate[9][6] = 2;
    let mut expected = input;
    for (i, j) in [(1, 4), (5, 4), (8, 6), (9, 6)] {
        expected[i][j] = X;
    }
    witnesses(COLS, &[input, alternate], expected);
    witnesses(
        ROWS,
        &[transpose(input), transpose(alternate)],
        transpose(expected),
    );
    // Every affected row would have just one gap if split incorrectly.
    assert_eq!(run(BOTH, input), Err(LIMIT));
}

#[test]
fn a_single_failed_period_withholds_every_period() {
    let mut grid = [[10; 10]; 14];
    grid[0][0] = 1;
    grid[1][0] = 2;
    for row in &mut grid {
        row[9] = 0;
    }
    assert!(run(COLS, grid).is_err());
    assert!(run(ROWS, transpose(grid)).is_err());
}

#[test]
fn six_threshold_counts_need_a_seventh_gap() {
    // A synthetic leavers column. With the 3 still visible, six hidden
    // twos have sum 12. Any other split would release a cheaper pattern.
    // With the 3 hidden as well, it can trade places with any of the six.
    let base = [602, 91, 15, 2, 3, 2, 2, 2, 33, 2, 89, 16, 2, 24];
    let mut expected = [base];
    let mut alternatives = Vec::new();
    for k in [3, 4, 5, 6, 7, 9, 12] {
        expected[0][k] = X;
        let mut v = base;
        v.swap(k, 4);
        alternatives.push([v]);
    }
    witnesses(ROWS, &alternatives, expected);
    let mut grid = [[20; 10]; 14];
    let mut output = grid;
    for i in 0..14 {
        grid[i][7] = base[i];
        output[i][7] = expected[0][i];
    }
    check(COLS, grid, output);
}

#[test]
fn a_tie_can_block_the_cheapest_complement() {
    // Moving either 4 to the final position changes the tie winner.
    // All five gaps are needed. Reordering the same counts changes the result.
    check(ROWS, [[2, 2, 4, 4, 2]], [[X; 5]]);
    check(ROWS, [[2, 2, 2, 4, 4]], [[X, X, X, X, 4]]);
}

#[test]
fn extreme_sum_can_replay_with_an_entirely_different_primary_set() {
    witnesses(ROWS, &[[[2, 2, 2, 6]], [[6, 0, 0, 6]]], [[X, X, X, 6]]);
    // A visible 6 before every gap would win the tie against the
    // alternative with three hidden positions.
    assert_ne!(run(ROWS, [[6, 2, 2, 2]]), Ok([[6, X, X, X]]));
}

#[test]
fn a_long_line_requires_reproducible_alternatives() {
    let mut grid = [[1; 100]];
    check(Rules { min: 3, ..ROWS }, grid, [[X; 100]]);
    grid[0].fill(2);
    // The shorter-line rule can use zeros plus one large complement.
    // Here the alternate line itself is outside the search limit.
    assert_eq!(run(ROWS, grid), Err(LIMIT));
}

#[test]
fn every_cell_can_vary_three_ways_in_an_eight_by_nine_grid() {
    let input = [[1; 9]; 8];
    let mut completions = vec![input];
    for j in 0..9 {
        for sign in [-1, 1] {
            let mut other = input;
            for i in (0..8).step_by(2) {
                let next = (j + 1) % 9;
                other[i][j] += sign;
                other[i][next] -= sign;
                other[i + 1][j] -= sign;
                other[i + 1][next] += sign;
            }
            completions.push(other);
        }
    }
    witnesses(Rules { min: 3, ..BOTH }, &completions, [[X; 9]; 8]);
    assert_eq!(run(Rules { min: 4, ..BOTH }, input), Err(LIMIT));
    assert_eq!(run(BOTH, [[0; 9]; 8]), Err(LIMIT));
}

fn pad<const N: usize>(block: Grid<N, N>) -> Grid<9, 9> {
    let mut grid = [[20; 9]; 9];
    for i in 0..N {
        grid[i][..N].copy_from_slice(&block[i]);
    }
    grid
}

#[test]
fn a_zero_subtotal_forces_the_cheapest_extra_gap() {
    let inputs = [
        pad([[0, 0, 3], [1, 1, 0], [1, 1, 0]]),
        pad([[1, 1, 1], [0, 1, 1], [1, 0, 1]]),
        pad([[1, 1, 1], [1, 0, 1], [0, 1, 1]]),
    ];
    let expected = pad([[X; 3]; 3]);
    witnesses(BOTH, &inputs, expected);
    witnesses(BOTH, &inputs.map(transpose), transpose(expected));
}

#[test]
fn two_gap_margins_can_switch_which_cell_is_primary() {
    let inputs = [
        pad([[2, 2], [1, 1]]),
        pad([[3, 1], [0, 2]]),
        pad([[1, 3], [2, 0]]),
    ];
    let expected = pad([[X; 2]; 2]);
    let rules = Rules { min: 3, ..BOTH };
    witnesses(rules, &inputs, expected);
    witnesses(rules, &inputs.map(transpose), transpose(expected));
}

#[test]
fn excluding_zero_keeps_a_positive_lower_bound() {
    let rules = Rules {
        zero: false,
        threshold: 3,
        min: 3,
        ..BOTH
    };
    let inputs = [
        pad([[2, 2], [2, 2]]),
        pad([[3, 1], [1, 3]]),
        pad([[1, 3], [3, 1]]),
    ];
    witnesses(rules, &inputs, pad([[X; 2]; 2]));
    assert_eq!(run(rules, pad([[1, 1], [1, 1]])), Err(LIMIT));
}

#[test]
fn work_guard_never_returns_an_unchecked_mask() {
    // The requested graph scan exceeds the large-grid work allowance.
    assert_eq!(run(BOTH, [[1; 64]; 64]), Err(LIMIT));
}

#[test]
fn regional_leavers_by_reason_with_both_totals_public() {
    // 33 regions by 14 reasons. The last six reasons are rare in 32
    // regions. Each adjacent pair of regions has two possible splits
    // that preserve both totals and change every one of the 192 gaps.
    let mut counts: Grid<33, 14> =
        std::array::from_fn(|i| std::array::from_fn(|j| 3 + ((i + 5) * (14 - j) % 79) as i32));
    let mut alternate = counts;
    let mut expected = counts;
    for i in (0..32).step_by(2) {
        for j in (8..14).step_by(2) {
            let value = ((i + j) % 3) as i32;
            for (grid, a) in [(&mut counts, value), (&mut alternate, (value + 1) % 3)] {
                grid[i][j] = a;
                grid[i][j + 1] = 2 - a;
                grid[i + 1][j] = 2 - a;
                grid[i + 1][j + 1] = a;
            }
            expected[i][j..j + 2].fill(X);
            expected[i + 1][j..j + 2].fill(X);
        }
    }
    witnesses(BOTH, &[counts, alternate], expected);
}

#[test]
fn cheaper_partners_do_not_always_survive_replay() {
    // A pair of hidden twos cannot change here. The visible 3 occurs
    // first and would win the tie against a split of 1 and 3. Hiding the
    // 9 instead of the earlier candidates lets all three positions vary.
    let original = [3767, 429, 74, 50, 3, 4, 4, 9, 132, 2, 664, 372, 2, 84];
    let alternatives = [7, 9, 12].map(|k| {
        let mut line = original;
        line.swap(7, k);
        [line]
    });
    let expected = [[3767, 429, 74, 50, 3, 4, 4, X, 132, X, 664, 372, X, 84]];
    witnesses(ROWS, &alternatives, expected);
    witnesses(COLS, &alternatives.map(transpose), transpose(expected));
}

#[test]
fn zero_margin_needs_room_for_a_three_in_the_witness_set() {
    // Both the top row and the last column need an extra gap in
    // the first input. The 3 is their cheapest common partner.
    let data = [
        pad([[0, 0, 3], [1, 2, 0], [2, 1, 0]]),
        pad([[1, 1, 1], [1, 1, 1], [1, 1, 1]]),
        pad([[1, 1, 1], [0, 2, 1], [2, 0, 1]]),
    ];
    let expected = pad([[X; 3]; 3]);
    witnesses(BOTH, &data, expected);
    witnesses(BOTH, &data.map(transpose), transpose(expected));
}
