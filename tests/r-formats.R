library(tablesuppress)

# Start with a non-square grid. Entirely hidden columns still need numeric
# missing values. Private metadata must not be carried into other formats.
df <- data.frame(a = c(1L, 7L, 7L), b = c(5L, 6L, 3L))
inputs <- list(matrix = as.matrix(df), data.frame = df,
               list = list(c(1L, 5L), c(7L, 6L), c(7L, 3L)))
if (requireNamespace("polars", quietly = TRUE)) {
    inputs$polars <- polars::as_polars_df(df)
}
if (requireNamespace("duckplyr", quietly = TRUE)) {
    inputs$duckdb <- duckplyr::as_duckdb_tibble(df)
}
as_values <- function(x, kind) {
    if (kind == "list") return(do.call(rbind, x))
    if (kind == "duckdb" || kind == "polars") x <- as.data.frame(x)
    unname(as.matrix(x))
}
expected <- matrix(c(NA, NA, 7, 5, 6, 3), nrow = 3)
for (from in names(inputs)) {
    for (to in c("same", names(inputs))) {
        kind <- if (to == "same") from else to
        for (marker in list(NA, -1L, "[c]")) {
            for (totals in c("none", "column")) {
                p <- suppression_policy(known_totals = "column", placeholder = marker,
                                        add_totals = totals)
                result <- suppress_table(inputs[[from]], policy = p, output = to)
                wanted <- expected
                if (totals == "column") wanted <- rbind(wanted, c(15, 14))
                wanted[is.na(wanted)] <- marker
                stopifnot(inherits(result, class(inputs[[kind]])[1]),
                          isTRUE(all.equal(as_values(result, kind), wanted)),
                          audit_table(inputs[[from]], result, policy = p)$status == "verified")
            }
        }
    }
}
for (to in names(inputs)) {
    table <- suppress_table(matrix(1, 2, 2), output = to)
    values <- as_values(table, to)
    stopifnot(is.numeric(values), all(is.na(values)))
}
