#!/usr/bin/env bash
set -euo pipefail

# R builds outside the checkout. A directory override would miss that build.
version=1.101.0
rustup toolchain install "$version" --profile minimal --component rustfmt --no-self-update
echo "RUSTUP_TOOLCHAIN=$version" >> "$GITHUB_ENV"
rustc +"$version" --version
