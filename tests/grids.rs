//! Numeric release contracts for the native entry point. X is a test-only
//! display marker. Input counts are non-negative, so zero stays unambiguous.
//! The workforce examples adapt HMPPS December 2025 tables 8a, 14b and 14c.
//! All counts are synthetic. No published redaction has been filled in.

use super::{INVALID, LIMIT, UNSAFE};
const X: i32 = -1;

#[derive(Clone, Copy, Debug)]
struct Rules {
    axes: i32,
    threshold: i32,
    zero: bool,
    min: i32,
    preview: bool,
}

const BOTH: Rules = Rules {
    axes: 3,
    threshold: 2,
    zero: true,
    min: 2,
    preview: false,
};
const ROWS: Rules = Rules { axes: 1, ..BOTH };
const COLS: Rules = Rules { axes: 2, ..BOTH };
const NONE: Rules = Rules { axes: 0, ..BOTH };
const PRIMARY: Rules = Rules {
    preview: true,
    ..BOTH
};

type Grid<const R: usize, const C: usize> = [[i32; C]; R];

fn run<const R: usize, const C: usize>(rules: Rules, input: Grid<R, C>) -> Result<Grid<R, C>, i32> {
    let config = [
        (R * C) as i32,
        R as i32,
        C as i32,
        rules.axes,
        rules.threshold,
        rules.zero as i32,
        rules.min,
        rules.preview as i32,
    ];
    let mut status = -99;
    let mut out = [[-99; C]; R];
    // SAFETY: nested arrays are contiguous. All four buffers are separate and
    // the dimensions above are derived from the actual array lengths.
    unsafe {
        super::ts_v1(
            config.as_ptr(),
            input.as_ptr().cast(),
            out.as_mut_ptr().cast(),
            &mut status,
        )
    }
    if status != 0 {
        assert_eq!(out, [[-99; C]; R], "failed call wrote a partial mask");
        return Err(status);
    }
    for i in 0..R {
        for j in 0..C {
            out[i][j] = match out[i][j] {
                0 => input[i][j],
                1 => X,
                v => panic!("unexpected mask value {v} at ({i}, {j})"),
            };
        }
    }
    Ok(out)
}

fn check<const R: usize, const C: usize>(rules: Rules, input: Grid<R, C>, expected: Grid<R, C>) {
    assert_eq!(run(rules, input), Ok(expected), "{rules:?} input {input:?}");
}

// Each alternate must actually produce exactly the same observable release.
// Numeric margins are checked directly, without the engine's graph or replay.
fn witnesses<const R: usize, const C: usize>(
    rules: Rules,
    inputs: &[Grid<R, C>],
    expected: Grid<R, C>,
) {
    let first = inputs[0];
    for &grid in inputs {
        check(rules, grid, expected);
        if rules.axes & 1 != 0 {
            for i in 0..R {
                let sum = |row: [i32; C]| row.into_iter().map(i64::from).sum::<i64>();
                assert_eq!(sum(grid[i]), sum(first[i]));
            }
        }
        if rules.axes & 2 != 0 {
            for j in 0..C {
                let sum = |x: &Grid<R, C>| x.iter().map(|row| i64::from(row[j])).sum::<i64>();
                assert_eq!(sum(&grid), sum(&first));
            }
        }
    }
    for (i, row) in expected.iter().enumerate() {
        for (j, &cell) in row.iter().enumerate() {
            if cell == X {
                let values: std::collections::BTreeSet<_> =
                    inputs.iter().map(|x| x[i][j]).collect();
                assert!(
                    values.len() >= rules.min as usize,
                    "({i},{j}) only has {values:?}"
                );
            }
        }
    }
}

mod primary {
    use super::*;

    #[test]
    fn annual_joiners_by_grade() {
        // Separate years with small groups next to large operational grades.
        let input = [
            [2, 0, 1, 4],
            [7, 5, 6, 12],
            [1, 2, 4, 1],
            [15, 0, 3, 1],
            [2314, 2421, 3853, 4307],
        ];
        check(
            PRIMARY,
            input,
            [
                [X, X, X, 4],
                [7, 5, 6, 12],
                [X, X, 4, X],
                [15, X, 3, X],
                [2314, 2421, 3853, 4307],
            ],
        );
        check(
            Rules {
                zero: false,
                ..PRIMARY
            },
            input,
            [
                [X, 0, X, 4],
                [7, 5, 6, 12],
                [X, X, 4, X],
                [15, 0, 3, X],
                [2314, 2421, 3853, 4307],
            ],
        );
        check(
            Rules {
                threshold: 4,
                ..PRIMARY
            },
            input,
            [
                [X, X, X, X],
                [7, 5, 6, 12],
                [X, X, X, X],
                [15, X, X, X],
                [2314, 2421, 3853, 4307],
            ],
        );
    }

    #[test]
    fn inclusive_cutoff_sweep() {
        for threshold in 0..=100 {
            for zero in [true, false] {
                let rules = Rules {
                    threshold,
                    zero,
                    ..PRIMARY
                };
                let gap = if zero { X } else { 0 };
                check(
                    rules,
                    [[0, threshold, threshold + 1]],
                    [[gap, if threshold == 0 { gap } else { X }, threshold + 1]],
                );
            }
        }
    }

    #[test]
    fn zero_is_a_policy_choice() {
        let grid = [[0, 4], [4, 0]];
        check(
            Rules {
                zero: false,
                ..BOTH
            },
            grid,
            grid,
        );
        check(PRIMARY, grid, [[X, 4], [4, X]]);
        check(BOTH, grid, [[X, X], [X, X]]);
    }

    #[test]
    fn no_totals_still_reveals_the_primary_range() {
        let grid = [[0, 1, 2, 3, 19]];
        check(Rules { min: 3, ..NONE }, grid, [[X, X, X, 3, 19]]);
        check(
            Rules {
                zero: false,
                ..NONE
            },
            grid,
            [[0, X, X, 3, 19]],
        );
        assert_eq!(
            run(
                Rules {
                    min: 3,
                    zero: false,
                    ..NONE
                },
                grid
            ),
            Err(UNSAFE)
        );
        assert_eq!(run(Rules { min: 4, ..NONE }, grid), Err(UNSAFE));
        assert_eq!(
            run(
                Rules {
                    threshold: 0,
                    ..NONE
                },
                grid
            ),
            Err(UNSAFE)
        );
        check(
            Rules {
                threshold: 0,
                zero: false,
                ..NONE
            },
            grid,
            grid,
        );
    }

    #[test]
    fn one_known_count_cannot_be_published_as_a_gap() {
        check(PRIMARY, [[2]], [[X]]);
        check(NONE, [[2]], [[X]]);
        for rules in [ROWS, COLS, BOTH] {
            assert_eq!(run(rules, [[2]]), Err(UNSAFE));
            check(rules, [[3]], [[3]]);
        }
    }

    #[test]
    fn extreme_threshold_does_not_overflow() {
        let grid = [[0, i32::MAX - 1, i32::MAX]];
        check(
            Rules {
                threshold: i32::MAX,
                min: 100,
                ..NONE
            },
            grid,
            [[X, X, X]],
        );
        check(
            Rules {
                threshold: i32::MAX - 1,
                ..PRIMARY
            },
            grid,
            [[X, X, i32::MAX]],
        );
    }
}

mod secondary {
    use super::*;

    #[test]
    fn exempt_zero_can_still_protect_a_neighbour() {
        // A known row sum of 13 lets either of the first two cells be 1.
        witnesses(
            Rules {
                zero: false,
                ..ROWS
            },
            &[[[1, 0, 12]], [[0, 1, 12]]],
            [[X, X, 12]],
        );
    }

    #[test]
    fn regional_leavers_by_reason() {
        let counts = [
            [81, 21, 1, 14, 26],
            [107, 25, 5, 12, 23],
            [96, 19, 2, 8, 41],
        ];
        let small = [
            [81, 21, X, 14, 26],
            [107, 25, 5, 12, 23],
            [96, 19, X, 8, 41],
        ];
        let protected = [[81, 21, X, X, 26], [107, 25, 5, 12, 23], [96, 19, X, X, 41]];
        // The two small counts already share a column. The cheapest second
        // column in these rows costs 14+8, versus 21+19, 26+41 or 81+96.
        for rules in [PRIMARY, NONE, COLS] {
            check(rules, counts, small);
        }
        for rules in [ROWS, BOTH] {
            witnesses(
                rules,
                &[
                    counts,
                    [
                        [81, 21, 2, 13, 26],
                        [107, 25, 5, 12, 23],
                        [96, 19, 1, 9, 41],
                    ],
                ],
                protected,
            );
        }
    }

    #[test]
    fn reasons_by_staff_group_with_column_margins() {
        let counts = [[1930, 448, 81], [183, 93, 26], [32, 9, 4], [16, 7, 1]];
        check(
            COLS,
            counts,
            [[1930, 448, 81], [183, 93, 26], [32, 9, X], [16, 7, X]],
        );
        check(
            ROWS,
            counts,
            [[1930, 448, 81], [183, 93, 26], [32, 9, 4], [16, X, X]],
        );
        check(
            BOTH,
            counts,
            [[1930, 448, 81], [183, 93, 26], [32, X, X], [16, X, X]],
        );
    }

    #[test]
    fn two_gaps_are_already_enough_in_a_rectangle() {
        witnesses(
            BOTH,
            &[[[1, 1, 17], [1, 1, 23]], [[2, 0, 17], [0, 2, 23]]],
            [[X, X, 17], [X, X, 23]],
        );
    }

    #[test]
    fn equal_costs_use_original_positions() {
        for _ in 0..8 {
            check(ROWS, [[1, 7, 7]], [[X, X, 7]]);
            check(COLS, [[1], [7], [7]], [[X], [X], [7]]);
            check(
                BOTH,
                [[8, 8, 8], [8, 1, 8], [8, 8, 8]],
                [[X, X, 8], [X, X, 8], [8, 8, 8]],
            );
        }
    }

    #[test]
    fn cheapest_neighbours_need_an_expensive_corner() {
        // Two local choices of 3 would force the 52. The least expensive
        // complete rectangle costs 1+15+3+4, including the top-left 1.
        check(
            BOTH,
            [[1, 3, 15, 17], [3, 52, 4, 3], [18, 5, 6, 9], [15, 6, 3, 4]],
            [[X, 3, X, 17], [X, 52, X, 3], [18, 5, 6, 9], [15, 6, 3, 4]],
        );
    }

    #[test]
    fn only_charge_the_cells_we_actually_hide() {
        check(
            BOTH,
            [[1, 8, 1], [3, 14, 3], [4, 11, 4]],
            [[X, 8, X], [X, 14, X], [4, 11, 4]],
        );
        check(
            BOTH,
            [[1, 2, 1], [3, 14, 3], [4, 11, 4]],
            [[X, X, X], [3, 14, 3], [X, X, X]],
        );
    }

    #[test]
    fn six_gaps_beat_seven_with_a_lower_sum() {
        // Six cells sum to 23. Replacing the 9 by 4 and 3 would cost 21.
        witnesses(
            BOTH,
            &[
                [[5, 1, 25], [2, 9, 4], [1, 5, 3]],
                [[6, 0, 25], [0, 11, 4], [2, 4, 3]],
            ],
            [[X, X, 25], [X, X, 4], [X, X, 3]],
        );
    }

    #[test]
    fn diagonal_primaries_force_a_six_cell_cycle() {
        // Both ways round the cycle close all rows and columns.
        // The extra counts cost 6+5+4 versus 8+8+7.
        witnesses(
            BOTH,
            &[
                [[1, 6, 8], [8, 1, 5], [4, 7, 1]],
                [[2, 5, 8], [8, 2, 4], [3, 7, 2]],
            ],
            [[X, X, 8], [8, X, X], [X, 7, X]],
        );
    }

    #[test]
    fn raising_the_threshold_changes_the_optimal_cycle() {
        let grid = [[4, 20, 7], [9, 4, 16], [12, 8, 4]];
        check(BOTH, grid, grid);
        check(
            Rules {
                threshold: 4,
                ..BOTH
            },
            grid,
            [[X, 20, X], [X, X, 16], [12, X, X]],
        );
    }
}

mod tertiary {
    use super::*;

    #[test]
    fn direct_witnesses_survive_a_deep_unrelated_branch() {
        // Regression from the generated rectangle suite. The cheapest
        // rectangle sums to 49. The three alternatives below all choose
        // it first. Following earlier releases of other completions used
        // to hit the depth limit before trying these three.
        let counts = [
            [9, 16, 23, 30, 0, 12, 19],
            [28, 6, 16, 26, 36, 14, 24],
            [15, 28, 9, 22, 35, 16, 29],
            [34, 18, 34, 18, 34, 18, 34],
            [21, 8, 27, 14, 33, 20, 7],
            [8, 30, 20, 10, 32, 22, 12],
            [27, 20, 13, 6, 31, 24, 17],
        ];
        let mut one = counts;
        one[0] = [8, 16, 23, 30, 1, 12, 19];
        one[5] = [9, 30, 20, 10, 31, 22, 12];
        let mut two = counts;
        two[0] = [7, 16, 23, 30, 2, 12, 19];
        two[5] = [10, 30, 20, 10, 30, 22, 12];
        witnesses(
            Rules { min: 3, ..BOTH },
            &[counts, one, two],
            [
                [X, 16, 23, 30, X, 12, 19],
                [28, 6, 16, 26, 36, 14, 24],
                [15, 28, 9, 22, 35, 16, 29],
                [34, 18, 34, 18, 34, 18, 34],
                [21, 8, 27, 14, 33, 20, 7],
                [X, 30, 20, 10, X, 22, 12],
                [27, 20, 13, 6, 31, 24, 17],
            ],
        );
    }

    #[test]
    fn two_gaps_per_margin_can_still_leave_a_bridge() {
        let counts = [[1, 1, 1, 9], [1, 1, 8, 7], [9, 6, 1, 1], [5, 3, 1, 1]];
        check(
            PRIMARY,
            counts,
            [[X, X, X, 9], [X, X, 8, 7], [9, 6, X, X], [5, 3, X, X]],
        );
        // Subtract visible cells from the public margins. Hidden amounts in
        // rows 1+2 sum to 5. Columns 1+2 account for 4 of those, fixing
        // row 1 column 3 at 1. The 3 is the cheapest extra gap to break this.
        witnesses(
            BOTH,
            &[
                counts,
                [[2, 0, 1, 9], [0, 2, 8, 7], [9, 6, 1, 1], [5, 3, 1, 1]],
                [[1, 1, 1, 9], [1, 1, 8, 7], [9, 6, 2, 0], [5, 3, 0, 2]],
                [[1, 2, 0, 9], [1, 1, 8, 7], [9, 6, 1, 1], [5, 2, 2, 1]],
            ],
            [[X, X, X, 9], [X, X, 8, 7], [9, 6, X, X], [5, X, X, X]],
        );
    }

    #[test]
    fn two_hidden_zeroes_are_both_known() {
        // The first two columns each need a second row. In row 1 the
        // hidden sum is zero, so we must open up the third column too.
        let counts = [[0, 0, 4], [1, 1, 7], [8, 6, 23]];
        check(PRIMARY, counts, [[X, X, 4], [X, X, 7], [8, 6, 23]]);
        witnesses(
            BOTH,
            &[counts, [[1, 1, 2], [0, 0, 9], [8, 6, 23]]],
            [[X, X, X], [X, X, X], [8, 6, 23]],
        );
    }

    #[test]
    fn zero_column_needs_a_second_row_of_suppression() {
        // Four primary gaps have degree two but column 2 has residual 0.
        // Adding just one gap to row 3 would expose it immediately.
        check(
            BOTH,
            [[2, 0, 3], [1, 0, 4], [5, 8, 7]],
            [[X, X, 3], [X, X, 4], [X, X, 7]],
        );
    }

    #[test]
    fn zero_block_needs_both_axes_and_the_corner() {
        // With the 3 still visible, the first two rows must spend their whole
        // totals (4+7) on column 3. All four original zeros would be known.
        check(BOTH, [[0, 0, 4], [0, 0, 7], [8, 6, 3]], [[X; 3]; 3]);
    }

    #[test]
    fn arithmetic_alternative_would_choose_a_different_rectangle() {
        // Hiding columns 1 and 3 leaves just one other completion. It would
        // hide columns 1 and 2 instead, giving away the entire first mask.
        // Five gaps leave a singleton column. Six are therefore necessary.
        check(BOTH, [[0, 3, 3], [1, 3, 3]], [[X, X, 3], [X, X, 3]]);
        witnesses(
            BOTH,
            &[[[1, 3, 2], [0, 3, 4]], [[0, 0, 6], [1, 6, 0]]],
            [[X, X, X], [X, X, X]],
        );
    }

    #[test]
    fn replay_can_reject_two_earlier_tied_partners() {
        // Six splits of 5 are possible by subtraction alone. With a
        // deterministic selection rule, only the final pair works here.
        witnesses(ROWS, &[[[3, 3, 2, 3]], [[3, 3, 3, 2]]], [[3, 3, X, X]]);
    }

    #[test]
    fn three_small_counts_can_identify_each_other() {
        // Of 28 ways to split 6 across the first three cells, every split
        // except (2,2,2) reaches an earlier release with this last count.
        witnesses(ROWS, &[[[2, 2, 2, 3]], [[0, 0, 0, 9]]], [[X, X, X, X]]);
    }

    #[test]
    fn next_verified_pattern_can_have_the_same_cost() {
        // Both candidate partners are 3. The earlier mask leaves the first
        // count fixed after accounting for the selection rule.
        witnesses(
            BOTH,
            &[
                [[0, 0, 1], [0, 2, 0], [1, 3, 3]],
                [[0, 1, 0], [0, 1, 1], [1, 3, 3]],
                [[0, 1, 0], [1, 1, 0], [0, 3, 4]],
                [[1, 0, 0], [0, 2, 0], [0, 3, 4]],
            ],
            [[X, X, X], [X, X, X], [X, 3, X]],
        );
    }

    #[test]
    fn eight_hidden_cells_can_still_be_one_short() {
        witnesses(
            BOTH,
            &[
                [[0, 1, 0], [1, 0, 0], [0, 3, 4]],
                [[0, 0, 1], [0, 0, 1], [1, 4, 2]],
                [[0, 1, 0], [0, 1, 0], [1, 2, 4]],
                [[1, 0, 0], [0, 1, 0], [0, 3, 4]],
            ],
            [[X; 3]; 3],
        );
    }

    #[test]
    fn third_value_required_for_every_gap() {
        let input = [[1, 2, 2, 3]];
        witnesses(
            ROWS,
            &[input, [[2, 1, 2, 3]], [[2, 2, 1, 3]]],
            [[X, X, X, 3]],
        );
        witnesses(
            Rules { min: 3, ..ROWS },
            &[
                input,
                [[0, 0, 0, 8]],
                [[8, 0, 0, 0]],
                [[0, 8, 0, 0]],
                [[0, 0, 8, 0]],
            ],
            [[X, X, X, X]],
        );
    }

    #[test]
    fn two_possibilities_are_distinct_from_three() {
        let a = [[1, 0], [0, 1]];
        let b = [[0, 1], [1, 0]];
        witnesses(BOTH, &[a, b], [[X; 2]; 2]);
        for grid in [a, b] {
            assert_eq!(run(Rules { min: 3, ..BOTH }, grid), Err(UNSAFE));
        }
    }
}

mod boundaries {
    use super::*;

    #[test]
    fn impossible_margins_must_refuse() {
        assert_eq!(run(BOTH, [[0, 0, 0], [3, 4, 5]]), Err(UNSAFE));
        assert_eq!(run(BOTH, [[0, 3], [0, 4], [0, 5]]), Err(UNSAFE));
        assert_eq!(run(ROWS, [[0, 0, 0]]), Err(UNSAFE));
        assert_eq!(run(COLS, [[0], [0], [0]]), Err(UNSAFE));
        assert_eq!(run(BOTH, [[1, 6, 7]]), Err(UNSAFE));
        assert_eq!(run(BOTH, [[1], [6], [7]]), Err(UNSAFE));
    }

    #[test]
    fn upper_bound_can_fix_a_whole_rectangle() {
        let m = i32::MAX;
        assert_eq!(run(BOTH, [[1, m], [m, m]]), Err(UNSAFE));
        witnesses(
            BOTH,
            &[[[1, m], [m, m - 1]], [[2, m - 1], [m - 1, m]]],
            [[X; 2]; 2],
        );
    }

    #[test]
    fn sixty_five_cells_must_not_return_a_partial_solution() {
        let mut grid = [[19; 13]; 5];
        check(BOTH, grid, grid);
        grid[4][12] = 2;
        assert_eq!(run(BOTH, grid), Err(LIMIT));
        let mut small = grid;
        small[4][12] = X;
        check(PRIMARY, grid, small);
        check(NONE, grid, small);
    }

    #[test]
    fn invalid_input_never_writes_a_mask() {
        for bad in [
            Rules { min: 1, ..BOTH },
            Rules { min: 101, ..BOTH },
            Rules {
                threshold: -1,
                ..BOTH
            },
            Rules { axes: 4, ..BOTH },
            Rules { axes: -1, ..BOTH },
        ] {
            assert_eq!(run(bad, [[1, 4], [5, 7]]), Err(INVALID));
        }
        assert_eq!(run(PRIMARY, [[1, 3], [-1, 9]]), Err(INVALID));
        assert_eq!(run(BOTH, [[0; 0]; 2]), Err(INVALID));
    }
}

#[path = "families.rs"]
mod families;

#[path = "large.rs"]
mod large;

#[path = "linked.rs"]
mod linked;
