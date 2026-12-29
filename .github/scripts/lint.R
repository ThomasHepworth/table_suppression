files <- list.files(c("R", "tests", ".github/scripts"), pattern = "\\.[Rr]$", full.names = TRUE)
lints <- lapply(files, lintr::lint)
for (issues in lints) {
    if (length(issues)) print(issues)
}
if (any(lengths(lints))) stop("R lint failed", call. = FALSE)
