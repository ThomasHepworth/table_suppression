# TableSuppress roadmap

**Target 4–8 January 2027** for the first public release of the single-table package, subject to the checks below. Both languages must make the same decision. A missed check delays publication. Version numbers after 0.1 describe the order of work, not promised dates.

## 0.1 · Make a release reproducible

- [x] Let an analyst go from counts to a checked table in one example. Run the README in Python and R. Build a searchable guide covering the choice of totals, private material, refusals and search limits.
- [x] Report changes to suppression decisions, the number of gaps, search limits and runtime in CI. Track test coverage and keep reproducible synthetic cases for every known difficult table.
- [x] Document private disclosure reporting, contributions and design choices. Generate draft release notes from the changelog.
- [ ] Verify the release candidate on every advertised platform and complete the release decision below.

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
- [ ] Investigate the remaining 16 withheld grids, starting with groups of tied counts at the threshold. Require evidence for every newly verified gap. A refusal is acceptable for 0.1.

## 0.4 · Protect related tables together

- [x] Start with small count grids and explicit shared cell identifiers. Check all declared equations together. Withhold the collection if evidence is insufficient. Test that totals of 5 for A+B+C and 3 for B+C expose A even if every cell is hidden.
- [x] Compare Rust with a separate enumerator for two overlapping rows. Test three-way links, both axes, strict protection levels and cases where pairwise checks miss a disclosure.
- [ ] Evaluate larger collections, hierarchies, overlapping subtotals and historical releases. Each needs explicit public constraints and independent validation before extending the scope.

## 1.0 · Independent review

Require external statistical disclosure review, documented assumptions and residual risks, compatibility tests on real publication workflows, a stable API and a migration policy. Never claim protection against information the engine has not been told about.

## Evidence from 30 December 2026

| Check | Result |
|---|---|
| Independent Rust observer | 178,724 inputs and 2,499,137 candidate patterns checked |
| Python and R | 4,838 matching outcomes including 100 synthetic workforce batches |
| Audit after format conversion | 192 Python and 180 R combinations preserved the verified result |
| [R preflight](docs/releases.md#review-the-cran-notes) | The development source passed all tests and manual checks on Linux. Two notes remain for the maintainer. |
| [Workforce benchmark](benchmarks/README.md) | 1,984 of 2,000 verified, 16 withheld, 84 complete batches |
| [Matched cases](benchmarks/README.md#compare-decisions-offline) | All 20 previously verified outputs unchanged. One additional 33 × 14 grid verified. Alternative inputs covered every one of its 186 hidden counts. |
| [Linked prototype](docs/linked.md) | Every displayed gap counts separately in both the gap count and hidden sum. A separate implementation checks small overlapping rows. |

The workforce results use synthetic grids based on published shapes. They cannot establish that existing public redactions are safe. A held table stays private. Review relationships across the publication even when every individual table passes.
