.refuse <- function(message, report, limit = FALSE) {
    report$status <- if (limit) "limit" else "refused"
    classes <- c(if (limit) "SearchLimitReached", "UnsafeTable", "error", "condition")
    stop(structure(list(message = message, call = NULL, report = report),
                   class = classes))
}

.mask <- function(x, report) {
    p <- report$policy
    # R stores matrices down columns. The shared engine breaks ties across
    # rows first, so flatten and reconstruct in the engine's row order.
    axes <- bitwOr(.axes[[p$known_totals]], .axes[[p$add_totals]])
    config <- as.integer(c(length(x), dim(x), axes, p$threshold,
                           p$suppress_zero, p$min_values, report$status == "preview"))
    mask <- .Call(C_ts_mask, config, as.integer(t(x)))
    if (is.logical(mask)) return(matrix(mask, nrow(x), ncol(x), byrow = TRUE))
    if (mask == 2L) .refuse("Insufficient alternative values under this policy", report)
    if (mask == 3L) .refuse("Table size or verification budget exceeded", report, TRUE)
    stop("The suppression engine failed", call. = FALSE)
}

.with_totals <- function(x, report) {
    p <- report$policy
    add <- .axes[[p$add_totals]]
    if (!add) return(x)
    # Sums can exceed the signed integer range. With at most a million
    # 32-bit counts, every possible total fits exactly in an R double.
    totals <- numeric()
    if (bitwAnd(add, 1L)) {
        if ("Total" %in% colnames(x)) stop("Duplicate Total column", call. = FALSE)
        if (is.null(colnames(x))) colnames(x) <- as.character(seq_len(ncol(x)))
        sums <- rowSums(x)
        totals <- sums
        x <- cbind(x, Total = sums)
    }
    if (bitwAnd(add, 2L)) {
        if ("Total" %in% rownames(x)) stop("Duplicate Total row", call. = FALSE)
        if (is.null(rownames(x))) rownames(x) <- as.character(seq_len(nrow(x)))
        sums <- colSums(x)
        totals <- c(totals, sums)
        x <- rbind(x, Total = sums)
    }
    if (report$status != "preview" &&
        any(totals <= p$threshold & (p$suppress_zero | totals > 0))) {
        .refuse("A requested total is itself sensitive", report)
    }
    x
}

suppress_table <- function(table, ..., suppression = "full",
                           threshold = policy$threshold,
                           suppress_zero = policy$suppress_zero,
                           min_values = policy$min_values,
                           known_totals = policy$known_totals,
                           add_totals = policy$add_totals,
                           count_columns = NULL, placeholder = policy$placeholder,
                           output = "same", return_report = FALSE,
                           policy = suppression_policy()) {
    if (...length()) stop("Use exact named arguments after table", call. = FALSE)
    if (!is.list(policy) || !identical(sort(names(policy)), sort(names(suppression_policy())))) {
        stop("Use a policy from suppression_policy()", call. = FALSE)
    }
    p <- suppression_policy(threshold = threshold, suppress_zero = suppress_zero,
                            min_values = min_values, known_totals = known_totals,
                            add_totals = add_totals, placeholder = placeholder)
    suppression <- .choice(suppression, c("full", "primary"), "suppression")
    return_report <- .flag(return_report, "return_report")
    output <- .choice(output, c("same", "matrix", "data.frame", "list",
                                "polars", "duckdb"), "output")
    input <- .input(table, count_columns)
    if (output == "same") output <- input$kind
    preview <- suppression == "primary"
    if (preview) {
        warning(structure(list(message = "Primary only. Totals may reveal hidden counts.",
                               call = NULL),
                          class = c("PrimaryOnlyWarning", "warning", "condition")))
    }
    report <- list(status = if (preview) "preview" else "pending", policy = p,
                   suppression = suppression, output = output, shape = input$shape,
                   count_columns = input$columns)
    result <- .with_totals(input$x, report)
    hidden <- .mask(input$x, report)
    if (is.character(p$placeholder)) {
        result <- matrix(sprintf("%.0f", result), nrow(result), ncol(result),
                         dimnames = dimnames(result))
    }
    # Replace only body cells. Linear positions change when a total row is added.
    result[which(hidden, arr.ind = TRUE)] <- p$placeholder
    public <- .render(result, output)
    if (!return_report) return(public)
    if (!preview) report$status <- "verified"
    report$hidden_cells <- sum(hidden)
    if (!preview) {
        report$primary_cells <- sum(.primary(input$x, p))
        report$additional_cells <- report$hidden_cells - report$primary_cells
        report$hidden_sum <- sum(input$x[hidden])
    }
    list(table = public, report = report)
}
