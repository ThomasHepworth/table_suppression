# Testing and releases

## What runs on a push?

[CI](../.github/workflows/ci.yml) runs on branch pushes and pull requests. It compares the full Git change list, including deletions and both sides of renames. A new branch or an unavailable base commit gets a full run.

| Change | Checks |
|---|---|
| Python, Python tests, packaging or `uv.lock` | Ruff and pytest with all optional backends |
| R, package metadata, help or native R wrapper | lintr, source build, `R CMD check` and R tests |
| Rust tests alone | rustfmt, warnings as errors and all Rust tests |
| Shared test cases, binding comparison or both language interfaces | Both binding suites and direct comparison |
| Shared Rust engine, workflow files or unclassified changes | All of the above |
| README, linked examples or frozen comparison inputs | Both interfaces and the shared cases |
| Other Markdown documentation | Routing checks and the documentation build |

CI compiles the Rust engine separately for the Python and R source tests. The installed interfaces call the same Rust entry point. The Python tests and builds use `uv.lock`. Run `uv lock` after changing Python requirements and commit the resulting lockfile. The R tests use the packages in `DESCRIPTION` and a dated CRAN snapshot.

The slower tests have separate steps. Each runs when its suite is selected. The Python job also reports branch coverage and compares the 40 synthetic cases in the job summary.

| Suite | Quick checks | Expensive checks |
|---|---|---|
| Python | `uv run pytest -m "not expensive"` | `uv run pytest -m expensive` |
| Rust | `./engine_tests` | `./engine_tests --ignored` |

Use `@pytest.mark.expensive` for slow Python tests. Reserve Rust's `#[ignore = "expensive: reason"]` for expensive tests. CI runs every ignored test. Follow the [development instructions](../CONTRIBUTING.md#work-locally) to build the test executable.

Run **Actions → CI → Run workflow** for every suite on demand. Select the workforce option to include the 100-batch [synthetic benchmark](../benchmarks/README.md). Everyday checks use local fixtures, so an unavailable government download cannot block them.

## Build without publishing

Edits to the build or release workflows, the R binary builder, native build settings or the wheel smoke test on `main` also run [Package builds](../.github/workflows/build.yml). These jobs have read-only repository permissions and save artifacts in Actions.

For a manual test choose **Actions → Release → Run workflow**. The manual run executes the full CI suite and builds the same packages as a release. Download the artifacts from the run. It does not create a tag, upload release assets or contact either registry for publication.

| Package | Assets |
|---|---|
| Python | Source archive and five wheels for Linux x64 and ARM64, macOS Intel and Apple Silicon, and Windows x64 |
| R | Source archive and four binaries for Linux x64, macOS Intel and Apple Silicon, and Windows x64 |

The build uses one runner per platform. Linux ARM64 builds only the Python wheel. Every other runner also reinstalls its R binary.

Each wheel contains a platform-specific shared library loaded through ctypes. It is independent of the CPython extension ABI. We use auditwheel on Linux. After building, CI removes Rust and Cargo from the test PATH, installs `tablesuppress` by name from the local wheel directory with source builds disabled, and tests on Python 3.10 and 3.14.

The R build links the same Rust engine into its native library. CI reinstalls the binary under its release filename and runs the R tests without Rust or Cargo on PATH. See the [Python](../API.md#install) and [R](../R_API.md#install) installation guides.

### Choose a build

Use the artifact names below when downloading a development build from Actions. The Ubuntu labels identify the build runners. Linux wheels also work on other distributions with a compatible glibc version. On macOS and Linux, match the R version and platform in the binary filename. On Windows, keep the standard `tablesuppress_<version>.zip` name so R recognises the package. Include the Windows R series in the release notes using the build log.

| Platform | Python | R |
|---|---|---|
| Windows x64 | `python-windows-2025` | `r-windows-2025` |
| macOS Apple Silicon | `python-macos-15` | `r-macos-15` |
| macOS Intel | `python-macos-15-intel` | `r-macos-15-intel` |
| Linux x64 | `python-ubuntu-24.04` | `r-ubuntu-24.04` |
| Linux ARM64 | `python-ubuntu-24.04-arm` | No binary |

## Prepare the release notes

Keep analyst-facing changes in [CHANGELOG.md](../CHANGELOG.md) under `## Unreleased`. When preparing a release, move the entry to a heading matching the Python version, for example `## 0.1.0`. Keep the heading free of dates or prefixes.

The Release workflow shows the matching notes in the version job summary. If only an unreleased entry exists, the summary marks it as a draft. Review the text before copying it into the GitHub release. GitHub’s **Generate release notes** groups labelled pull requests using [the project categories](../.github/release.yml). Review direct commits separately.

## Publish a GitHub release

1. For a stable release set the same `X.Y.Z` in `pyproject.toml` and `DESCRIPTION`. Update `uv.lock` with `uv lock`. Commit the changes and check the manual build.
2. Publish a [GitHub release](https://github.com/ThomasHepworth/table_suppression/releases/new) at that commit with tag `vX.Y.Z`. For an alpha, beta or release candidate use the exact Python version, such as `v0.1.0a1`, and tick **Set as a pre-release**. R can keep its development version for a prerelease.
3. Follow the [Release workflow](../.github/workflows/release.yml). It checks the versions, reruns CI and builds the matrix. After every build passes, it attaches the tested packages and `SHA256SUMS`. This requires GitHub Actions to be allowed to write release assets after publication. Existing assets are never overwritten.

Publishing the release starts the workflow. A tag push or draft alone does not publish packages. A failed build leaves the GitHub release visible. Inspect the failed job before retrying. If assets have already been uploaded, check them before removing or replacing anything.

## Set up PyPI

The [Release workflow](../.github/workflows/release.yml) uses [Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/). GitHub issues a short-lived identity token to the publish job. You do not need a PyPI API token or a GitHub secret.

### Register the publisher

In [GitHub environments](https://github.com/ThomasHepworth/table_suppression/settings/environments), create `pypi`. Under **Deployment branches and tags**, choose **Selected branches and tags** and add a **Tag** rule for `v*`. You can also require a reviewer.

For the first upload, sign in to PyPI and [add a pending publisher](https://pypi.org/manage/account/publishing/). Choose **GitHub**. If you already own the project on PyPI, add the publisher in the project's **Publishing** settings instead.

| PyPI field | Enter |
|---|---|
| PyPI project name | `tablesuppress` |
| Owner | `ThomasHepworth` |
| Repository name | `table_suppression` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

Use the filename alone for **Workflow name**. GitHub displays the workflow as **Release**. A pending publisher creates the project on the first successful upload. It does not reserve the name.

### Enable uploads

Run **Actions → Release → Run workflow** to check the builds. This dry run skips publication and cannot test PyPI authentication.

When ready, add `PYPI_PUBLISH` with the value `true` under [GitHub Actions repository variables](https://github.com/ThomasHepworth/table_suppression/settings/variables/actions). The job checks this **repository variable** before entering the environment. Delete the variable or set it to `false` to disable uploads.

[Publish a stable GitHub release](#publish-a-github-release) with matching Python and R versions. A prerelease only uploads assets to GitHub. On a stable release, once the assets are attached, `uv` checks PyPI for existing files and uploads the five tested wheels. The source archives stay on GitHub so pip cannot fall back to compiling Rust.

Check the first release in a clean environment with `python -m pip install tablesuppress`. Then update the development install links in the README and both API guides.

## Prepare CRAN

The R source archive is `tablesuppress_X.Y.Z.tar.gz` with an underscore. The Python source archive uses a hyphen. Submit only the R source to CRAN.

Before the first submission, replace the GitHub no-reply address in `DESCRIPTION` with a monitored maintainer email, confirm the licence and authors, review optional dependencies and prepare the release notes. Rebuild from the corrected commit. Run `R CMD check --as-cran tablesuppress_X.Y.Z.tar.gz` and review all diagnostics on the intended platforms.

Follow the [CRAN policy](https://cran.r-project.org/web/packages/policies.html) and [submission form](https://cran.r-project.org/submit.html). The maintainer must confirm by email. The workflow leaves this step manual.

### Review the CRAN notes

On 30 December 2026, `R CMD check --as-cran` reported **no errors, no warnings and two notes** on Linux with R 4.5.0. The PDF and HTML manuals passed. The check used the development version `0.1.0.9000`. Run it again on the release source.

- **Incoming feasibility.** Use the stable version and a monitored email address. Check that the optional Polars package is still available from the R-universe URL in `Additional_repositories`. If the note remains, explain this optional backend in the submission comments.
- **Top-level files.** The `engine/` directory contains the Rust source shared with Python. R needs these files to compile the package. Include that explanation in the submission comments if the note remains.

## Update CI dependencies

Use full commit SHAs for external actions, including those inside local composite actions. Check upstream composite actions for floating references before updating. Local workflows and actions use the commit being tested. The runner labels select an OS version. GitHub still updates the base images and system utilities.

- Change Python and uv in [setup-python](../.github/actions/setup-python/action.yml). Match uv in the isolated PyPI job, which runs without a checkout. Update the two wheel test versions in [Package builds](../.github/workflows/build.yml).
- Update the Rust toolchain in [setup-rust.sh](../.github/scripts/setup-rust.sh). This pin applies to CI builds only.
- Set the same R version in [CI](../.github/workflows/ci.yml) and Package builds. Update the CRAN snapshot in [install-r.R](../.github/scripts/install-r.R) and the matching Linux Polars archive and SHA-256 from [R-universe](https://rpolars.r-universe.dev/bin/linux/resolute-x86_64/4.6/src/contrib/PACKAGES) together.
- Review the GitHub CLI release checksum and workforce workbook checksum before changing either download.

Run `uv run --locked --only-group ci python -m unittest discover -s .github/scripts` to check workflow references, release settings and test selection.
