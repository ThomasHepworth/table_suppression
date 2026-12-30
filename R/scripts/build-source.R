# R CMD build only packages files inside one directory. Stage the shared
# sources and test fixtures in a temporary copy so the checkout stays clean.
build_source <- function(root = getwd()) {
    temp <- tempfile("r-source-")
    dir.create(temp)
    on.exit(unlink(temp, recursive = TRUE))
    stopifnot(file.copy(file.path(root, "R"), temp, recursive = TRUE))
    package <- file.path(temp, "R")
    native <- file.path(package, "src", "rust")
    tests <- file.path(package, "tests")
    dir.create(native)
    dir.create(tests)
    files <- function(path, pattern) {
        paths <- list.files(file.path(root, path), pattern, full.names = TRUE)
        stopifnot(length(paths) > 0L)
        paths
    }
    stopifnot(
        all(file.copy(files("rust", "[.]rs$"), native)),
        all(file.copy(files("tests/R", "[.]R$"), tests)),
        file.copy(file.path(root, "tests/data/suppression_cases.json"), tests)
    )
    status <- system2(file.path(R.home("bin"), "R"),
                      c("CMD", "build", "--no-manual", shQuote(package)))
    if (status != 0L) stop("R source build failed")
}

if (sys.nframe() == 0L) build_source()
