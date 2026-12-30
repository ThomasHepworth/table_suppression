# Tests live outside the R package, so select the same configuration explicitly.
options(lintr.linter_file = normalizePath("R/.lintr", mustWork = TRUE))
files <- list.files(c("R/R", "tests/R", "R/scripts"), pattern = "\\.[Rr]$", full.names = TRUE)
lints <- lapply(files, lintr::lint)
for (issues in lints) {
    if (length(issues)) print(issues)
}
if (any(lengths(lints))) stop("R lint failed", call. = FALSE)
