# Work outside the source tree. On Linux R can use the same filename for
# the source and binary, so each has its own staging directory.
root <- getwd()
source("R/scripts/build-source.R")
dir.create("release", showWarnings = FALSE)
work <- tempfile("r-build-")
dir.create(work)
setwd(work)
dir.create("binary")
dir.create("installed")
dir.create("testlib")

run_r <- function(...) {
    status <- system2(file.path(R.home("bin"), "R"), c("CMD", ...))
    if (status != 0L) stop("R package command failed")
}

build_source(root)
source_file <- list.files(pattern = "^tablesuppress_.*[.]tar[.]gz$")
stopifnot(length(source_file) == 1L)
setwd("binary")
run_r("INSTALL", "--build", "--preclean", "--library=../installed",
      file.path("..", source_file))
archive <- list.files(pattern = "^tablesuppress_.*[.](zip|tgz|tar[.]gz)$")
stopifnot(length(archive) == 1L)

# Use the same filename that will be on the GitHub release.
ext <- sub("^.*?[.](tar[.]gz|tgz|zip)$", "\\1", archive, perl = TRUE)
series <- paste(R.version$major, strsplit(R.version$minor, ".", fixed = TRUE)[[1]][1], sep = ".")
version <- packageVersion("tablesuppress", lib.loc = "../installed")
# R for Windows derives the package name from the zip filename. It only
# recognises the standard numeric version suffix, e.g. tablesuppress_0.1.0.zip.
name <- archive
if (.Platform$OS.type != "windows") {
    name <- sprintf("tablesuppress_%s_R%s_%s.%s", version, series, R.version$platform, ext)
    stopifnot(file.rename(archive, name))
}
message("Testing ", name, " with R ", series, " on ", R.version$platform)

# Reinstall and use the binary without the Rust toolchain on PATH.
paths <- strsplit(Sys.getenv("PATH"), .Platform$path.sep, fixed = TRUE)[[1]]
tools <- c("rustc", "cargo")
for (tool in tools) {
    exe <- if (.Platform$OS.type == "windows") paste0(tool, ".exe") else tool
    paths <- paths[!file.exists(file.path(paths, exe))]
}
Sys.setenv(PATH = paste(paths, collapse = .Platform$path.sep))
stopifnot(!any(nzchar(Sys.which(tools))))
testlib <- normalizePath("../testlib")
if (identical(.Platform$pkgType, "source")) {
    run_r("INSTALL", "--library=../testlib", name)
} else {
    install.packages(name, lib = testlib, repos = NULL, type = "binary")
}
.libPaths(c(testlib, .libPaths()))
stopifnot(normalizePath(dirname(find.package("tablesuppress"))) == testlib)
for (script in c("r-api.R", "review.R", "linked.R")) {
    source(file.path(root, "tests", "R", script), local = new.env())
}

stopifnot(file.copy(name, file.path(root, "release", name)))
if (Sys.info()[["sysname"]] == "Linux") {
    stopifnot(file.copy(file.path("..", source_file), file.path(root, "release")))
}
