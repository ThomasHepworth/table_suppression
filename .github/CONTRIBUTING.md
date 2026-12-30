# Contributing to TableSuppress

Bring a small, synthetic grid and describe the public totals and the protection rule. Explain what a reader could infer and what you expect the software to do. Discuss changes to release decisions before changing the algorithm. See [private reporting](SECURITY.md) if a disclosure is possible.

## Find your way around

| Directory | Contents |
|---|---|
| `python/` | Python project, dependencies and the `table_suppress` module |
| `R/` | R package, native wrapper, help, linting and build scripts |
| `rust/` | Shared suppression algorithm and its C interface |
| `tests/` | Language suites, shared data, benchmarks and binding comparisons |
| `examples/` | Runnable Python example |
| `docs/` | API guides, illustrations, benchmarks, roadmap and release notes |

## Work locally

Start in the repository root. For source builds, install Rust 1.70 or later and a linker. The R package also needs GNU make and the usual C toolchain for R packages. On Windows use 64-bit Rtools for your R version and install the Rust GNU target with `rustup target add x86_64-pc-windows-gnu`.

### Python

```sh
cd python
uv sync --locked --all-extras --no-editable
uv run --no-sync pytest
uv run --no-sync python ../examples/suppress_tables.py
cd ..
```

Run `uv lock` in `python/` after changing its dependencies. To lint the whole repository, run `uv run --project python --no-sync ruff check --config python/pyproject.toml . .github/scripts` from the root.

### R

Install pak first. The source builder copies the shared Rust code and tests into a temporary directory, leaving the working tree alone.

```sh
Rscript -e 'options(repos = c(getOption("repos"), polars = "https://rpolars.r-universe.dev")); pak::pkg_install(c("deps::R", "lintr"), dependencies = "all")'
Rscript R/scripts/lint.R
Rscript R/scripts/build-source.R
R CMD check --no-manual tablesuppress_*.tar.gz
```

### Rust

```sh
rustc --edition 2021 -D warnings -O --test rust/lib.rs -o rust_tests
./rust_tests --include-ignored
```

### Documentation

Run `uv run --project python --locked --only-group docs python docs/build.py` and serve the generated site with `python -m http.server --directory docs/site`. The [release guide](../docs/releases.md) covers CI and publishing.

## Review a change

- Keep numerical decisions in Rust and conversions in the two bindings. Include refusal and invalid input cases. Compare outputs and error types with `uv run --project python python tests/check_bindings.py` after installing both packages.
- Establish expected results by hand or independent enumeration. For an alternative input, rerun suppression and compare all visible cells, gaps and public totals. A second binding calling the same code tests consistency only.
- Run `uv run --project python python tests/benchmarks/compare.py`. Investigate every regression and any changed tie. The frozen results record old behaviour. Never regenerate them just to make CI green.
- Update the guides, examples and [changelog](../docs/changelog.md). Include test commands and results with your pull request. Use synthetic inputs only, including in logs and screenshots.
