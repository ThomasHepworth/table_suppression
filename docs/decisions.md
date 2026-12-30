# Design decisions

## One engine for both languages

Rust receives complete integer grids in row order. Python and R translate table formats, preserve only public labels and reconstruct results after a successful call. This makes the same fixtures useful for both interfaces. The compiler is needed for source builds.

## Minimise the number of gaps first

Choose the verified pattern hiding the fewest cells. Compare the sum of hidden counts next and break ties in row-major order. Stable input order matters. Cost weights would change what a reader could infer, so a weighted policy would need its own verification.

## A gap is observable

A reader can use the positions of gaps and the published algorithm. For every hidden cell, require enough different integer values compatible with the released figures and the same choice of gaps. Arithmetic bounds alone cannot prove that. If the proof budget runs out the interface withholds the entire result.

## Share the explanation, keep diagnostics private

Use the synthetic examples for training. Never publish original values, primary positions, extra gaps, bounds or explanations alongside a real release. They could invalidate the assumptions used for verification.
