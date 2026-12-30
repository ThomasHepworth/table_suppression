# Changelog

## Unreleased

### For analysts

- Install the Python wheel or a matching R binary without installing Rust. Source builds still need the compiler.
- Suppress small counts in Python and R with the same Rust engine. Choose which totals readers know, which totals to add, the threshold, how to handle zero, the placeholder and the minimum number of possible values.
- Keep as many figures visible as possible. Break ties using the sum of the hidden counts, then input order. Withhold a result if the engine cannot verify the pattern.
- Save settings in a reusable policy. Audit an existing redaction against its source, review the decision in either language or generate a private Python walkthrough.
- Verify an additional synthetic workforce grid where several hidden zeros share a total with a single complementary count.

### Experimental

- Check small linked grids together in Python and R. A count hidden in two tables costs two gaps and contributes twice to the hidden sum. This feature needs independent review before use in a publication.

### For maintainers

- Run worked examples, a frozen benchmark, independent observer tests and checks across both languages. Build the searchable guide, five Python wheels, four R binaries and both source archives in GitHub Actions.
