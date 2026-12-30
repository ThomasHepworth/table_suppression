library(tablesuppress)

# Use the checked-in examples during R CMD check. The parity tool supplies
# additional cases produced by the installed Python binding.
path <- Sys.getenv("TABLESUPPRESS_CASES", "suppression_cases.json")
if (!requireNamespace("jsonlite", quietly = TRUE)) {
    if (nzchar(Sys.getenv("TABLESUPPRESS_CASES"))) stop("Install jsonlite for parity tests")
} else {
    cases <- jsonlite::fromJSON(path, simplifyVector = FALSE)
    as_grid <- function(rows) {
        do.call(rbind, lapply(rows, function(row) {
            unlist(lapply(row, function(x) if (is.null(x)) NA_integer_ else x))
        }))
    }
    for (case in cases) {
        args <- c(list(table = as_grid(case$rows), return_report = TRUE), case$policy)
        got <- tryCatch(suppressWarnings(do.call(suppress_table, args)), error = identity)
        if (!is.null(case$error)) {
            if (!identical(class(got)[1], case$error)) stop("Wrong error in ", case$name)
        } else {
            expected <- as_grid(case$expected)
            if (inherits(got, "error")) stop(case$name, " failed. ", conditionMessage(got))
            if (!isTRUE(all.equal(unname(got$table), expected, tolerance = 0))) {
                stop("Wrong output in ", case$name)
            }
            if (!is.null(case$hidden) && got$report$hidden_cells != case$hidden) {
                stop("Wrong hidden count in ", case$name)
            }
        }
        if (!is.null(case$status) && !identical(got$report$status, case$status)) {
            stop("Wrong status in ", case$name)
        }
    }
    cat(length(cases), "shared cases passed\n")
}
