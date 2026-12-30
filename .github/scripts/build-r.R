# Work outside the source tree. On Linux R can use the same filename for
# the source and binary, so each has its own staging directory.
root <- getwd()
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

run_r("build", "--no-manual", shQuote(root))
source_file <- list.files(pattern = "^tablesuppress_.*[.]tar[.]gz$")
stopifnot(length(source_file) == 1L)
setwd("binary")
run_r("INSTALL", "--build", "--preclean", "--library=../installed",
      file.path("..", source_file))
archive <- list.files(pattern = "^tablesuppress_.*[.](zip|tgz|tar[.]gz)$")
stopifnot(length(archive) == 1L)

# Reinstall the built archive and exercise the actual binary in isolation.
testlib <- normalizePath("../testlib")
if (identical(.Platform$pkgType, "source")) {
    run_r("INSTALL", "--library=../testlib", archive)
} else {
    install.packages(archive, lib = testlib, repos = NULL, type = "binary")
}
.libPaths(c(testlib, .libPaths()))
stopifnot(normalizePath(dirname(find.package("tablesuppress"))) == testlib)
for (script in c("r-api.R", "review.R", "linked.R")) {
    source(file.path(root, "tests", script), local = new.env())
}

ext <- sub("^.*?[.](tar[.]gz|tgz|zip)$", "\\1", archive, perl = TRUE)
series <- paste(R.version$major, strsplit(R.version$minor, ".", fixed = TRUE)[[1]][1], sep = ".")
name <- sprintf("tablesuppress_%s_R%s_%s.%s", packageVersion("tablesuppress"),
                series, R.version$platform, ext)
stopifnot(file.copy(archive, file.path(root, "release", name)))
if (Sys.info()[["sysname"]] == "Linux") {
    stopifnot(file.copy(file.path("..", source_file), file.path(root, "release")))
}
