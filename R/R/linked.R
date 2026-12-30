suppress_linked <- function(tables, links, ..., policy = suppression_policy(), output = "same") {
    if (...length()) stop("Use exact names after links", call. = FALSE)
    p <- .checked_policy(policy)
    output <- .choice(output, c("same", "matrix", "data.frame", "list",
                                "polars", "duckdb"), "output")
    if (!is.list(tables) || is.data.frame(tables) || length(tables) < 2 ||
        !is.list(links) || is.data.frame(links) || length(tables) != length(links)) {
        stop("Supply at least two tables and one ID grid per table")
    }
    if (!is.null(names(links)) && !identical(names(links), names(tables))) {
        stop("Named link grids must match tables in order")
    }
    axes <- bitwOr(.axes[[p$known_totals]], .axes[[p$add_totals]])
    if (!axes) stop("Linked tables need row or column totals")
    report <- list(status = "pending", policy = p)
    inputs <- lapply(tables, .input, selection = NULL)
    ids <- counts <- dims <- integer()
    for (i in seq_along(inputs)) {
        x <- inputs[[i]]$x
        if (length(counts) + length(x) > 64) .refuse("Linked cell limit", report, TRUE)
        keys <- .input(links[[i]], NULL)$x
        if (!identical(dim(keys), dim(x))) stop("ID grids must match input dimensions")
        ids <- c(ids, as.integer(t(keys)))
        counts <- c(counts, as.integer(t(x)))
        dims <- c(dims, dim(x))
    }
    config <- as.integer(c(length(counts), length(inputs), axes, p$threshold,
                           p$suppress_zero, p$min_values))
    hidden <- .Call(C_ts_linked, config, dims, counts, ids)
    if (!is.logical(hidden)) {
        if (hidden == 1L) stop("Use distinct positive IDs per grid and consistent shared counts")
        if (hidden == 2L) .refuse("No jointly protected release", report)
        if (hidden == 3L) .refuse("Linked search limit", report, TRUE)
        stop("The linked engine failed")
    }
    offset <- 0L
    public <- vector("list", length(inputs))
    names(public) <- names(tables)
    for (i in seq_along(inputs)) {
        input <- inputs[[i]]
        x <- input$x
        mask <- matrix(hidden[offset + seq_along(x)], nrow(x), byrow = TRUE)
        offset <- offset + length(x)
        out <- .with_totals(x, report)
        if (is.character(p$placeholder)) {
            out <- matrix(sprintf("%.0f", out), nrow(out), dimnames = dimnames(out))
        }
        out[which(mask, arr.ind = TRUE)] <- p$placeholder
        public[[i]] <- .render(out, if (output == "same") input$kind else output)
    }
    public
}
