# TableSuppress roadmap

**Target 4–8 January 2027** for the first public release of the single-table package, subject to the checks below. Both languages must make the same decision. A missed check delays publication. Version numbers after 0.1 describe the order of work, not promised dates.

## 0.1 · Make a release reproducible

- [x] Let an analyst go from counts to a checked table in one example. Run the README in Python and R. Publish a searchable guide covering the choice of totals, private material, refusals and search limits.
- [x] Report changes to suppression decisions, the number of gaps, search limits and runtime in CI. Track test coverage and keep reproducible synthetic cases for every known difficult table.
- [ ] Document private disclosure reporting, contributions, design choices and release notes. Build and reinstall the actual wheels and R packages on all advertised platforms.

### Release decision

1. Run the Rust tests including the exhaustive observer, both interfaces with every optional format, cross-language comparisons, documentation checks and 100 synthetic workforce batches. Review every change to a previously verified release. Never count an inconclusive search as a successful verification.
2. Review the [release instructions](docs/releases.md). Confirm the maintainer address, authors and licence, the PyPI publisher and the protected deployment environment. Set matching stable versions, update the lock file and changelog, then run the full Release dry run at that commit.
3. Inspect five wheels, four R binaries and two sources. Resolve any platform failure or explicitly review a change in platform support. Check the R source with a full CRAN preflight and explain outstanding notes. Confirm a private reporting route.
4. A maintainer approves the tag and publishes the GitHub release. Verify checksums and clean installs from the distribution channels. Submit to CRAN separately. An external registry may take longer than the release window.

## 0.2 · Explain and audit

- [x] Reuse a validated suppression policy across tables in either language.
- [x] Give reviewers a private account of the primary and additional gaps, hidden sum, effective settings and decision. Illustrate it on a small example.
- [x] Check an existing redaction against its source. Report exact arithmetic bounds, visible sensitive counts and mismatches. Distinguish arithmetic uncertainty from reproducing the engine's fully verified decision.

## 0.3 · Reduce inconclusive results

- [x] Investigate repeated threshold counts and tied partners first. Compare 17 withheld workforce grids and three square stress cases against matched controls. Keep the fewest gaps, then smallest sum, then input order.
- [x] Validate any shortcut against independent enumeration and unchanged public outputs. Review limits on workload, recursion and memory. Keep failures closed.

## 0.4 · Protect related tables together

- [x] Start with small count grids and explicit shared cell identifiers. Check all declared equations together. Withhold the collection if evidence is insufficient. Test that totals of 5 for A+B+C and 3 for B+C expose A even if every cell is hidden.
- [ ] Validate the joint ranking and replay independently. Later consider hierarchies, overlapping subtotals, historical releases and scale. Each needs explicit public constraints.

## 1.0 · Independent review

Require external statistical disclosure review, documented assumptions and residual risks, compatibility tests on real publication workflows, a stable API and a migration policy. Never claim protection against information the engine has not been told about.

## Current evidence

The [40 matched cases](benchmarks/README.md) track changes independently of the full workload. The current engine verifies one additional 33 × 14 grid and leaves 16 of 2,000 workforce grids inconclusive. The [small linked prototype](docs/linked.md) counts each printed gap and charges its value on each appearance. The independent observer covers small overlapping rows. Broader linked releases, independent external review and registry setup remain open.
