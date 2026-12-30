.primary <- function(x, p) x <= p$threshold & (p$suppress_zero | x > 0)

explain_suppression <- function(table, ..., policy = suppression_policy(), count_columns = NULL) {
    if (...length()) stop("Use exact named arguments after table", call. = FALSE)
    suppress_table(table, policy = policy, count_columns = count_columns,
                   output = "matrix", return_report = TRUE)$report
}

.checked_policy <- function(policy) {
    if (!is.list(policy) || !identical(sort(names(policy)), sort(names(suppression_policy())))) {
        stop("Use a policy from suppression_policy()", call. = FALSE)
    }
    do.call(suppression_policy, policy)
}

audit_table <- function(table, suppressed_table, ..., policy = suppression_policy(),
                        count_columns = NULL, placeholder = policy$placeholder) {
    if (...length()) stop("Use exact named arguments after suppressed_table", call. = FALSE)
    p <- .checked_policy(policy)
    marker <- .marker(placeholder)
    x <- .input(table, count_columns)$x
    axes <- bitwOr(.axes[[p$known_totals]], .axes[[p$add_totals]])
    report <- list(policy = p, status = "preview")
    original <- .with_totals(x, report)
    if (inherits(suppressed_table, c("polars_data_frame", "duckplyr_df",
                                     "duckdb_relation", "tbl_duckdb_connection"))) {
        suppressed_table <- as.data.frame(suppressed_table)
    }
    if (is.list(suppressed_table) && !is.data.frame(suppressed_table)) {
        if (!length(suppressed_table) || any(lengths(suppressed_table) != ncol(original))) {
            stop("Invalid candidate rows")
        }
        suppressed_table <- do.call(rbind, suppressed_table)
    }
    y <- as.matrix(suppressed_table)
    if (!identical(dim(y), dim(original)) || !(is.character(y) || is.numeric(y) || is.logical(y))) {
        stop("Candidate must match the selected counts and requested totals")
    }
    if (any(is.nan(y))) stop("Use NA for a missing count")
    mask <- if (is.na(marker)) is.na(y) else !is.na(y) & y == marker
    body <- matrix(FALSE, nrow(y), ncol(y))
    body[seq_len(nrow(x)), seq_len(ncol(x))] <- TRUE
    if (any(mask & !body)) stop("An added total cannot be hidden")
    visible <- y[!mask]
    expected <- original[!mask]
    if (is.character(y)) expected <- sprintf("%.0f", expected)
    if (anyNA(visible) || (length(visible) && is.logical(visible)) || any(visible != expected)) {
        stop("A visible count or total differs from the source")
    }
    exposed <- which(!mask & .primary(original, p), arr.ind = TRUE)
    hidden <- mask[seq_len(nrow(x)), seq_len(ncol(x)), drop = FALSE]
    config <- as.integer(c(length(x), dim(x), axes, 0, 1, 2, 0))
    b <- .Call(C_ts_bounds, config, as.integer(t(x)), as.logical(t(hidden)))
    if (length(b) == 1L) {
        if (b == 3L) .refuse("Arithmetic audit limit reached", report, TRUE)
        stop("The arithmetic audit failed")
    }
    k <- which(as.vector(t(hidden)))
    cells <- data.frame(row = (k - 1L) %/% ncol(x) + 1L, column = (k - 1L) %% ncol(x) + 1L,
                        minimum = b[2 * k - 1], maximum = b[2 * k])
    status <- "unsafe"
    if (!nrow(exposed) && all(as.double(cells$maximum) - cells$minimum + 1 >= p$min_values)) {
        report$status <- "pending"
        status <- tryCatch({
            chosen <- .mask(x, report)
            if (all(chosen == hidden)) "verified" else "arithmetic_only"
        }, SearchLimitReached = function(e) "limit", UnsafeTable = function(e) "unverified")
    }
    list(status = status, cells = cells, exposed = unname(exposed))
}
