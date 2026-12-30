# Contributing to TableSuppress

Bring a small, synthetic grid and describe the public totals and the protection rule. Explain what a reader could infer and what you expect the software to do. Discuss changes to release decisions before changing the algorithm. See [private reporting](SECURITY.md) if a disclosure is possible.

## Work locally

The [Python wheel](API.md#install) and [R binary](R_API.md#install) already contain the compiled engine. Installing from a checkout or directly from GitHub builds it locally.

For Python source builds, install Rust 1.70 or later and a linker. For R, also install GNU make and the usual C toolchain for R packages. On Windows use 64-bit Rtools for your R version and install the Rust GNU target with `rustup target add x86_64-pc-windows-gnu`.

To install from a local checkout use `python -m pip install .` or `R CMD INSTALL .`. For the development environment, install uv and run the Python and Rust checks from the repository root.

```sh
uv sync --locked --all-extras --no-editable
uv run --no-sync ruff check . .github/scripts
uv run --no-sync pytest
rustc --edition 2021 -D warnings -O --test engine/lib.rs -o engine_tests
./engine_tests --include-ignored
```

Use `uv lock` after changing Python dependencies.

For R, install pak first. These commands also exercise the optional table formats.

```sh
Rscript -e 'options(repos = c(getOption("repos"), polars = "https://rpolars.r-universe.dev")); pak::pkg_install(c("deps::.", "lintr"), dependencies = "all")'
Rscript .github/scripts/lint.R
R CMD build --no-manual .
R CMD check --no-manual tablesuppress_*.tar.gz
```

Run `uv run --locked --only-group docs python tools/docs.py` and serve the generated site with `python -m http.server --directory site`. To enable deployment, select GitHub Actions as the Pages source and set the repository variable `PUBLISH_DOCS=true`. A successful documentation build on main can then deploy.

## Review a change

- Keep numerical decisions in Rust and conversions in the two bindings. Include refusal and invalid input cases. Compare outputs and error types with `uv run python tools/check_bindings.py` after installing both packages.
- Establish expected results by hand or independent enumeration. For an alternative input, rerun suppression and compare all visible cells, gaps and public totals. A second binding calling the same code tests consistency only.
- Run `uv run python benchmarks/compare.py`. Investigate every regression and any changed tie. The frozen results record old behaviour. Never regenerate them just to make CI green.
- Update the guides, examples and [changelog](CHANGELOG.md). Include test commands and results with your pull request. Use synthetic inputs only, including in logs and screenshots.
