# Use the same CRAN snapshot for the test packages and their dependencies.
cran <- "https://packagemanager.posit.co/cran/__linux__/noble/2026-12-29"
suggests <- read.dcf("R/DESCRIPTION")[1L, "Suggests"]
packages <- trimws(strsplit(suggests, ",", fixed = TRUE)[[1L]])
# The R-universe binary imports rlang and S7. It is outside the CRAN snapshot.
deps <- c(setdiff(packages, "polars"), "lintr", "rlang", "S7")
install.packages(deps, repos = cran, Ncpus = 2L)
install.packages(Sys.getenv("POLARS_ARCHIVE"), repos = NULL, type = "source")
for (pkg in c(packages, "lintr")) loadNamespace(pkg)
