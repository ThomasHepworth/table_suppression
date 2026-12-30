# Testing and releases

## What runs on a push?

[CI](../.github/workflows/ci.yml) checks the files changed on each branch push and pull request. A new branch, a missing base commit or a manual run gets the full suite.

| Change | Checks |
|---|---|
| `python/`, `tests/python/` or the worked example | Ruff, pytest with all optional backends and the example |
| `R/` or `tests/R/` | lintr, source build, R CMD check and R tests |
| `tests/rust/` | Formatting, warnings as errors and all Rust tests |
| Shared Rust source, CI or unrecognised files | All suites |
| Shared data, benchmarks, README or linked examples | Both interfaces and their direct comparison |
| Other guides | Routing checks and the documentation build |

A change touching both interfaces also runs [the comparison](../tests/check_bindings.py). It runs the same grids through Python and R and checks the results agree. The [Rust tests](../tests/rust/oracle.rs) independently check what a reader can infer.

The slower tests have separate steps. Use `@pytest.mark.expensive` in Python and `#[ignore = "expensive: reason"]` in Rust. CI runs both groups. Choose **Actions → CI → Run workflow** and select the workforce option for 100 extra [benchmark batches](benchmarks.md).

## Check a release without publishing

Use **Actions → Release → Run workflow**. It runs every suite and builds the packages. It cannot publish to a registry, create tags or attach files to a release. Changes to packaging on main also trigger [Package builds](../.github/workflows/build.yml).

| Platform | Python wheel | R binary |
|---|---|---|
| Windows x64 | Yes | Yes |
| macOS Apple Silicon and Intel | Both | Both |
| Linux x64 | Yes | Yes |
| Linux ARM64 | Yes | No |

Both source archives include the Rust files from `rust/`. CI builds each wheel from its source archive, repairs Linux wheels and tests them on Python 3.10 and 3.14 without Rust on the path. The R job reinstalls its binary and tests it without Rust too.

## Configure PyPI once

1. Create the [GitHub environment](https://github.com/ThomasHepworth/table_suppression/settings/environments) `pypi`. Restrict deployment to tags matching `v*`. Enable **Required reviewers**, select a maintainer and save. If the release author is the sole reviewer, leave **Prevent self-review** off. Disable admin bypass.
2. Register a [pending publisher](https://pypi.org/manage/account/publishing/) for the first release. For an existing project, use its Publishing settings. No API token is needed.

| PyPI field | Value |
|---|---|
| Project name | `table_suppress` |
| Owner | `ThomasHepworth` |
| Repository | `table_suppression` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

When ready to accept uploads, set the [repository variable](https://github.com/ThomasHepworth/table_suppression/settings/variables/actions) `PYPI_PUBLISH` to `true`. Leave it unset or set it to `false` to disable them.

## Publish a GitHub release

1. For a stable release, set the same `X.Y.Z` in `python/pyproject.toml` and `R/DESCRIPTION`. Update the [changelog](changelog.md) under a matching version heading. Run `uv lock --project python` and commit the changes. Check the manual build at that commit.
2. Publish a GitHub release for tag `vX.Y.Z`. A draft or tag push alone does nothing. For a prerelease use the exact Python version, e.g. `v0.1.0a1`, and tick **Set as a pre-release**. R can keep its development version.
3. [Release](../.github/workflows/release.yml) checks the versions, repeats CI and builds the packages. It attaches the five wheels, four R binaries, two source archives and `SHA256SUMS`. Check the files before approval. Existing assets are never overwritten.
4. Only enabled stable releases proceed to PyPI. Choose **Review deployments**, select `pypi` and approve or reject the deployment. The workflow checks the run's approval history before uploading. Missing approval or a failed lookup blocks the upload. Only wheels go to PyPI.

## Prepare CRAN

Submit the R source `tablesuppress_X.Y.Z.tar.gz` manually. The Python source is `table_suppress-X.Y.Z.tar.gz`.

Before submission, replace the no-reply address in `R/DESCRIPTION` with a monitored email, confirm authors and licence, and check optional packages including Polars. Run `Rscript R/scripts/build-source.R`, then `R CMD check --as-cran tablesuppress_*.tar.gz`. Review all diagnostics against [CRAN policy](https://cran.r-project.org/web/packages/policies.html). The maintainer confirms the [submission](https://cran.r-project.org/web/packages/submit.html) by email.

## Update CI dependencies

Use full commit SHAs for external actions. Local actions and workflows use the commit under test. The versioned runners receive system updates from GitHub.

- Set Python and uv in [setup-python](../.github/actions/setup-python/action.yml). Match uv in the isolated publish job. Update the two smoke-test Python versions in Package builds.
- Set Rust in [setup-rust.sh](../.github/scripts/setup-rust.sh). The pin applies to CI only.
- Set the same R version in CI and Package builds. Update the CRAN snapshot in [install-test-deps.R](../R/scripts/install-test-deps.R) and the matching Linux Polars checksum together.
- Verify checksums before changing the GitHub CLI or workforce download.

Run `uv run --project python --locked --only-group ci python -m unittest discover -s .github/scripts` to check routing, pins and publication rules.
