library(tablesuppress)

fails <- function(expr, class = "error") {
    caught <- tryCatch({force(expr); NULL}, error = identity)
    stopifnot(inherits(caught, class))
    invisible(caught)
}

x <- matrix(c(5, 1, 25, 2, 9, 4, 1, 5, 3), nrow = 3, byrow = TRUE,
            dimnames = list(c("North", "Central", "South"), c("A", "B", "C")))
original <- x
public <- x
public[, 1:2] <- NA
p <- suppression_policy(add_totals = "both", placeholder = "[c]")
result <- suppress_table(x, policy = p, return_report = TRUE)
stopifnot(identical(x, original),
          identical(result$table[, "C"], c(North = "25", Central = "4",
                                            South = "3", Total = "32")),
          all(result$table[1:3, 1:2] == "[c]"),
          identical(unname(result$table["Total", ]), c("8", "15", "32", "55")),
          identical(result$report$status, "verified"),
          result$report$hidden_cells == 6L,
          identical(result$report$policy, p),
          is.null(attr(result$table, "report")))
# Reusing a policy never carries an override or an earlier result forward.
stopifnot(isTRUE(all.equal(suppress_table(x, policy = p, placeholder = NA,
                                         add_totals = "none"), public)),
          identical(suppress_table(x, policy = p), result$table))
seen <- FALSE
preview <- withCallingHandlers(
    suppress_table(x, suppression = "primary", threshold = 5, return_report = TRUE),
    PrimaryOnlyWarning = function(w) {
        seen <<- TRUE
        invokeRestart("muffleWarning")
    }
)
stopifnot(seen, preview$report$status == "preview",
          preview$report$hidden_cells == 7L, preview$table[2, 2] == 9L)

# The selected positions alone define the counts and their order.
df <- data.frame(secret = c("red", "green", "blue"), as.data.frame(x))
attr(df, "private") <- x
attr(df$C, "private") <- "do not copy"
out <- suppress_table(df, count_columns = c("A", "B", "C"), return_report = TRUE)
stopifnot(is.data.frame(out$table), isTRUE(all.equal(as.matrix(out$table), public)),
          identical(names(out$table), c("A", "B", "C")),
          identical(out$report$shape, c(3L, 4L)),
          identical(out$report$count_columns, c("A", "B", "C")),
          is.null(attr(out$table, "private")), is.null(attr(out$table$C, "private")))
stopifnot(identical(suppress_table(df, count_columns = 2:4), out$table))
tied <- data.frame(A = 1, B = 7, C = 7)
reordered <- suppress_table(tied, count_columns = c("A", "C", "B"), known_totals = "row")
stopifnot(is.na(reordered$C), reordered$B == 7, identical(names(reordered), c("A", "C", "B")))
stopifnot(identical(suppress_table(list(list("private", 1, 7, 9)), count_columns = 2:4,
                                   known_totals = "row"), list(c(NA_integer_, NA_integer_, 9L))))
stopifnot(identical(suppress_table(matrix(c(0, 1, 2, 3), 1), known_totals = "none",
                                   suppress_zero = FALSE, placeholder = -1),
                    matrix(c(0, -1, -1, 3), 1)))

# No partial output when a column, added total or release fails.
err <- fails(suppress_table(matrix(1), return_report = TRUE), "UnsafeTable")
stopifnot(err$report$status == "refused", is.null(err$table))
fails(suppress_table(matrix(c(1, 1), 1), known_totals = "none", add_totals = "row"),
      "UnsafeTable")
large <- matrix(1, 8, 9)
stopifnot(all(is.na(suppress_table(large, min_values = 3))))
err <- fails(suppress_table(large, min_values = 4), "SearchLimitReached")
stopifnot(inherits(err, "UnsafeTable"), err$report$status == "limit", is.null(err$table))
m <- matrix(12, 8, 9)
m[1, 1:2] <- c(1, 2)
stopifnot(sum(is.na(suppress_table(m, known_totals = "row"))) == 2L)
fails(suppress_table(m, known_totals = "row", add_totals = "column"), "SearchLimitReached")

# Totals can exceed signed 32-bit integers. Text releases must stay exact.
wide <- matrix(c(1, 1, .Machine$integer.max, .Machine$integer.max), nrow = 1)
stopifnot(suppress_table(wide, known_totals = "row", add_totals = "row")[1,5] == 4294967296,
          suppress_table(wide, known_totals = "row", add_totals = "row",
                         placeholder = "~")[1,5] == "4294967296")

# Invalid inputs and partial argument names never fall back to defaults.
for (v in list(NA, TRUE, Inf, NaN, -1, 2^31, "1", 0.5, 1i)) fails(suppress_table(matrix(v)))
for (v in list(0, 1, -1.5, NaN, Inf, "", " +7 ", "2", FALSE, "  ")) {
    fails(suppress_table(x, placeholder = v))
}
for (bad in list(NULL, list(), list(1:2, 1:3), data.frame(a = factor("1")),
                 matrix(numeric(), nrow = 0L, ncol = 2L), matrix(1L, 1001L, 1000L))) {
    fails(suppress_table(bad))
}
for (v in list(0, c(1, 1), 1.1, 4, "missing", character(), NA, TRUE)) {
    fails(suppress_table(x, count_columns = v))
}
fails(suppress_table(x, min_values = 1))
fails(suppress_table(x, min_values = 101))
fails(suppress_table(x, threshold = TRUE))
fails(suppress_table(x, suppress_zero = 1))
fails(suppress_table(x, known_totals = "rows"))
fails(suppress_table(x, add_totals = "col"))
fails(suppress_table(x, supp = "primary"))
fails(suppress_table(x, suppression = "secondary"))
fails(suppress_table(x, output = "excel"))
fails(suppress_table(x, policy = list(threshold = 1)))
fails(suppress_table(data.frame(Total = c(3, 5)), add_totals = "row"))
rownames(x)[1] <- "Total"
fails(suppress_table(x, add_totals = "column"))
# Direct calls with mismatched lengths cannot read past the end of a vector.
fails(.Call(tablesuppress:::C_ts_mask, integer(8), 1L))

# R's two-way table() is an integer matrix with a class attribute.
cross <- table(c("N", "N", "S", "S"), c("A", "B", "A", "B"))
stopifnot(is.matrix(suppress_table(cross)), all(is.na(suppress_table(cross))))
