//! Joint observations at the native boundary. Every printed gap counts.
use super::{Rules, BOTH, ROWS, X};
use crate::{linked::ts_linked_v1, LIMIT, UNSAFE};

fn release<const N: usize>(
    rule: Rules,
    dims: &[[i32; 2]],
    counts: [i32; N],
    ids: [i32; N],
) -> Result<[i32; N], i32> {
    assert_eq!(dims.iter().map(|[r, c]| (r * c) as usize).sum::<usize>(), N);
    let cfg = [
        N as i32,
        dims.len() as i32,
        rule.axes,
        rule.threshold,
        rule.zero as i32,
        rule.min,
    ];
    let mut mask = [-99; N];
    let mut status = -99;
    // SAFETY: sizes come from the arrays above. All buffers are disjoint.
    unsafe {
        ts_linked_v1(
            cfg.as_ptr(),
            dims.as_ptr().cast(),
            counts.as_ptr(),
            ids.as_ptr(),
            mask.as_mut_ptr(),
            &mut status,
        )
    }
    if status != 0 {
        assert_eq!(mask, [-99; N], "partial result on refusal");
        return Err(status);
    }
    Ok(std::array::from_fn(|k| match mask[k] {
        0 => counts[k],
        1 => X,
        _ => panic!("invalid native flag"),
    }))
}

#[test]
fn all_three_totals_together_reveal_what_no_pair_can() {
    // A+B = B+C = C+A = 4 implies A=B=C=2. Every pair permits at least
    // the two alternatives with alternating counts 1 and 3.
    for ids in [[1, 2, 2, 3], [2, 3, 3, 1], [3, 1, 1, 2]] {
        for x in 1..=3 {
            assert_eq!(
                release(ROWS, &[[1, 2]; 2], [x, 4 - x, 4 - x, x], ids),
                Ok([X; 4])
            );
        }
    }
    assert_eq!(
        release(ROWS, &[[1, 2]; 3], [2; 6], [1, 2, 2, 3, 3, 1]),
        Err(UNSAFE)
    );
}

#[test]
fn three_copies_of_a_partner_cost_three_times_its_value() {
    // Each printed 1 must be hidden. All rows need a second gap. The
    // alternatives cost 4+7+x or 3*6. The first 6 wins the tie at x=7.
    for x in 4..=9 {
        let expected = if x < 7 {
            [X, 6, X, X, 6, X, X, 6, X]
        } else {
            [X, X, 4, X, X, 7, X, X, x]
        };
        assert_eq!(
            release(
                ROWS,
                &[[1, 3]; 3],
                [1, 6, 4, 1, 6, 7, 1, 6, x],
                [7, 2, 3, 7, 2, 4, 7, 2, 5]
            ),
            Ok(expected)
        );
    }
}

#[test]
fn preserve_a_shared_partner_even_if_an_unshared_gap_costs_more() {
    // Hiding the two 6s and the 3 alongside the primary would cost 16
    // across four gaps. Two gaps cost 21 and win on the first criterion.
    for x in 0..=2 {
        assert_eq!(
            release(
                ROWS,
                &[[1, 3]; 2],
                [x, 6, 21 - x, 6, 3, 4],
                [1, 2, 3, 2, 4, 5]
            ),
            Ok([X, 6, X, 6, 3, 4])
        );
    }
}

#[test]
fn two_dimensional_margins_narrow_the_shared_range() {
    // With all margins fixed, the top-left count fixes every other cell.
    // The two grids allow 0..=3 and 2..=6 respectively. Their intersection
    // gives two witnesses for *every* gap and cannot supply a third.
    for x in 2..=3 {
        let counts = [x, 3 - x, 3 - x, x + 1, x, 6 - x, 6 - x, x - 2];
        let links = [1, 2, 3, 4, 1, 5, 6, 7];
        assert_eq!(release(BOTH, &[[2, 2]; 2], counts, links), Ok([X; 8]));
        assert_eq!(
            release(Rules { min: 3, ..BOTH }, &[[2, 2]; 2], counts, links),
            Err(UNSAFE)
        );
    }
}

#[test]
fn reject_over_budget_collections_before_returning_even_one_table() {
    // Repeated identifiers across tables do not relax either limit.
    assert_eq!(release(ROWS, &[[1, 1]; 65], [3; 65], [1; 65]), Err(LIMIT));
    assert_eq!(
        release(
            ROWS,
            &[[1, 7]; 2],
            [3; 14],
            [1, 2, 3, 4, 5, 6, 7, 1, 8, 9, 10, 11, 12, 13]
        ),
        Err(LIMIT)
    );
}
