# Workforce suppression benchmark

Can a team run a batch of 20 numeric tables and focus its review on the difficult cases? This benchmark measures both how many grids the engine verifies and how long it takes.

## Reproduce the run

Install the package from this checkout. Download the [December 2025 HMPPS bulletin tables](https://assets.publishing.service.gov.uk/media/699d794d07d7bff3604d6be2/hmpps-workforce-statistics-tables-dec-2025_final_file.ods) from the [MoJ release](https://www.gov.uk/government/statistics/hm-prison-probation-service-workforce-quarterly-december-2025). Save the original ODS outside the checkout as `../tables.ods`. The script checks the file hash before using its worksheet positions. It only needs Python's standard library and TableSuppress.

```sh
python -m pip install ./python
python tests/benchmarks/workforce.py ../tables.ods
python tests/benchmarks/workforce.py ../tables.ods --batches 100
python tests/benchmarks/workforce.py ../tables.ods --squares --batches 3
```

To compare the same grids across R and Python, install both interfaces and the R package `jsonlite`. Then run

```sh
python tests/check_bindings.py --workforce ../tables.ods --batches 100
```

This checks each published cell, the number of hidden counts and the status of each call. It also checks that refusals have the same error type in both languages.

The benchmark script prints every grid in the first batch and every subsequent refusal. To reproduce one batch, pass its seed, for example `--seed 2031`. A seed is a random number generator setting. All runs use the same publication.

## What the grids represent

The benchmark selects 20 separate blocks of headcounts from nine worksheets. A block contains one set of mutually exclusive categories. It excludes labels, overlapping subtotals, total rows, percentages and full-time equivalents.

| Source | Blocks | Body of each block | Known totals |
|---|---:|---:|---|
| 6a, 6b · structure | 2 | 33 × 10 | Column |
| 7a, 7b · function | 2 | 13 × 10 | Column |
| 8a, 8c · grade | 2 | 25 × 10 | Column |
| 9a, 9b · age | 2 | 5 × 10 | Column |
| 13 · service at leaving | 4 | 11 × 10 | Column |
| 14a, 14b · reason for leaving | 7 | 14 × 10 | Column |
| 14c · structure by reason | 1 | 33 × 14 | Both |

For the 19 time series, each column represents a period. The periods overlap so the benchmark never adds them across a row. For 14c it assumes a reader knows both sets of totals. Each grid is checked separately.

The counts are **synthetic**. The script perturbs larger figures by roughly 10%, draws counts of 0 to 2 for small values and fills published gaps with independent draws of 0 to 4. It never fits missing values to published totals. All sums are computed from the new counts. The policy includes zeros, hides counts up to and including 2 and requires at least two possible values for every hidden cell.

This tests the engine on a realistic mix of shapes and small counts. It cannot validate the original redactions, reconcile overlapping periods or assess disclosure across the whole publication. A team still needs to check those links.

## Results

One run on Linux x86-64 with Python 3.12.16 and Rust 1.85.1, using the installed package and Python lists. Timings include the constructor, suppression and materialisation of the result. They exclude reading the workbook, generating inputs, checking outputs and writing files. They include time spent on unsuccessful attempts.

| Workload | Verified | Reached a limit |
|---|---:|---:|
| First batch, previous engine at `9e44c2a` | 9 of 20 | 11 |
| First batch, revised engine | 20 of 20 | 0 |
| 100 batches, seeds 2025 to 2124 | 1,983 of 2,000 | 17 |
| Only grids with primary cells in those batches | 1,083 of 1,100 | 17 |
| Regional leavers grid with both sets of totals | 91 of 100 | 9 |

In the first batch, nine tables had no small counts. The previous engine stopped on all 11 others at the 64-cell size check. The revised engine checked 3,402 counts in about 12 ms. It hid 595 primary cells and 12 additional cells.

Across 100 batches, **83 completed fully**. Each remaining batch had one grid withheld. Median time per batch was 7.7 ms and the slowest took 460 ms. Nine stops were on the joint regional grid and eight on the time series. Results depend on the inputs and machine.

The separate `--squares` test takes the top left corner of the synthetic 14c grid and recomputes both margins. For seeds 2025 to 2027 the engine verified two out of three cases at each size. It withheld the 6 × 6 case for seed 2026, the 7 × 7 case for 2025 and the 8 × 8 case for 2027. These are small, deliberately dense stress tests. Shrinking a real table changes the equations a reader can use.

The script checks that primary cells are hidden, visible counts are unchanged and no margin has a single gap or a hidden sum of zero. The [native tests](../tests/rust/large.rs) go further by checking distinct underlying grids against the same public result. The [small-table tests](../tests/rust/oracle.rs) independently enumerate possible releases and their ranking.

A search limit counts work, including how many earlier choices the engine has to check. It is independent of wall-clock time. A limit leaves the whole grid unavailable. Keep that grid for review, check the declared totals and any linked releases, and retain the original protection settings.

## Compare decisions offline

Run `uv run --project python python tests/benchmarks/compare.py` on a checkout. The job summary compares the current package with a frozen run at `fc2809e`. It uses the 17 withheld workforce grids and three square stress cases, each paired with a previously verified control of the same shape and policy. Each record contains the synthetic inputs, block, seed, policy and observed result.

The sample deliberately over-represents difficult cases. A limit is inconclusive. Newly verified cases need independent review. A change to a formerly verified output fails CI pending investigation, even if the number of gaps is unchanged. Use the full workforce run to measure completion rates. Never replace the baseline just to hide a regression.

## Release candidate update

On the same 100 seeds, allowing a forced partner to move across several hidden zeros verified **1,984 of 2,000** grids. This includes 1,084 of 1,100 grids with small counts and 84 complete batches. Sixteen grids still reached the search limit. The earlier figures above describe the frozen run.

Run `uv run --project python python tests/benchmarks/witnesses.py` for 14c, seed 2110. It finds alternative inputs by transferring one count around cycles and runs the package again. Across 127 alternatives, every one of the 186 hidden counts changes at least once, without changing a single gap, visible count or declared total. This is a regression check for this grid and policy.

In the baseline, 15 of the 17 withheld grids had a declared row or column with at least two primary counts all equal to 2. This also happens in successful cases. Keep these ties in the test suite and investigate them separately from the zero-sum case.
