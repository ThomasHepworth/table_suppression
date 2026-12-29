.check_names <- function(labels) {
    if (anyNA(labels) || any(!nzchar(labels)) || anyDuplicated(labels)) {
        stop("Use unique, nonempty labels", call. = FALSE)
    }
}

.positions <- function(selection, labels, width) {
    if (is.null(selection)) return(seq_len(width))
    if (!length(selection) || anyNA(selection) || anyDuplicated(selection) ||
        is.object(selection) || !is.null(dim(selection))) {
        stop("Select unique count columns", call. = FALSE)
    }
    if (is.character(selection)) {
        selection <- match(selection, labels)
    }
    if (!is.numeric(selection) || any(!is.finite(selection)) ||
        any(selection != trunc(selection)) || any(selection < 1 | selection > width)) {
        stop("Use existing column names or one-based positions", call. = FALSE)
    }
    as.integer(selection)
}

.counts <- function(x) {
    if (inherits(x, "integer64")) {
        if (!requireNamespace("bit64", quietly = TRUE)) {
            stop("Install bit64 to read integer64 counts", call. = FALSE)
        }
        x <- as.double(x)
    }
    if (!is.numeric(x) || is.object(x) || !is.null(dim(x)) ||
        any(!is.finite(x)) || any(x < 0 | x > .Machine$integer.max) ||
        any(x != trunc(x))) {
        stop("Counts must be whole numbers from 0 to 2147483647", call. = FALSE)
    }
    as.integer(x)
}

.input <- function(table, selection) {
    # Materialise a relation once. Never re-run a query to build public output.
    if (inherits(table, "table") && is.matrix(table)) table <- unclass(table)
    if (inherits(table, "polars_data_frame")) {
        kind <- "polars"
        table <- as.data.frame(table)
    } else if (inherits(table, c("duckplyr_df", "duckdb_relation", "tbl_duckdb_connection"))) {
        kind <- "duckdb"
        table <- as.data.frame(table)
    } else if (is.data.frame(table)) {
        kind <- "data.frame"
    } else if (is.matrix(table) && !is.object(table)) {
        kind <- "matrix"
    } else if (is.list(table) && !is.object(table) && is.null(dim(table))) {
        kind <- "list"
    } else {
        stop("Supply a matrix, data frame, list of rows, Polars frame or DuckDB table",
             call. = FALSE)
    }

    if (kind == "list") {
        nr <- length(table)
        nc <- if (nr) length(table[[1L]]) else 0L
        if (any(lengths(table) != nc)) stop("Ragged input", call. = FALSE)
        columns <- rows <- NULL
    } else {
        nr <- nrow(table)
        nc <- ncol(table)
        columns <- colnames(table)
        rows <- rownames(table)
        .check_names(columns)
        .check_names(rows)
    }
    idx <- .positions(selection, columns, nc)
    if (nr < 1 || !length(idx) || nr > 1000000 / length(idx)) {
        stop("Expected 1 to 1000000 selected cells", call. = FALSE)
    }

    # Construct a fresh matrix. No attributes, unselected columns or
    # connection objects from the private input can travel with the result.
    x <- matrix(0L, nr, length(idx))
    if (kind == "list") {
        for (i in seq_len(nr)) {
            row <- table[[i]]
            if (!is.null(dim(row)) || is.object(row)) stop("Expected plain rows", call. = FALSE)
            x[i, ] <- if (is.list(row)) {
                vapply(row[idx], .counts, integer(1L), USE.NAMES = FALSE)
            } else {
                .counts(row[idx])
            }
        }
    } else {
        for (j in seq_along(idx)) {
            v <- if (kind == "matrix") table[, idx[j]] else table[[idx[j]]]
            x[, j] <- .counts(v)
        }
    }
    if (!is.null(columns)) colnames(x) <- columns[idx]
    if (!is.null(rows)) rownames(x) <- rows
    list(x = x, kind = kind, shape = c(nr, nc),
         columns = if (is.null(columns)) idx else columns[idx])
}

.render <- function(x, output) {
    if (output == "matrix") return(x)
    if (output == "list") {
        return(lapply(seq_len(nrow(x)), function(i) unname(x[i, ])))
    }
    if (is.null(colnames(x))) colnames(x) <- paste0("column_", seq_len(ncol(x)))
    frame <- as.data.frame(x, stringsAsFactors = FALSE, optional = TRUE)
    if (output == "data.frame") return(frame)
    rownames(frame) <- NULL
    if (output == "polars") {
        if (!requireNamespace("polars", quietly = TRUE)) {
            stop("Install polars for Polars output", call. = FALSE)
        }
        return(polars::as_polars_df(frame))
    }
    if (!requireNamespace("duckplyr", quietly = TRUE)) {
        stop("Install duckplyr for DuckDB output", call. = FALSE)
    }
    .check_names(tolower(names(frame)))
    duckplyr::as_duckdb_tibble(frame)
}
