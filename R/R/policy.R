.axes <- c(none = 0L, row = 1L, column = 2L, both = 3L)

.choice <- function(x, allowed, name) {
    if (!is.character(x) || length(x) != 1L || !is.null(dim(x)) ||
        is.object(x) || !x %in% allowed) {
        stop(name, " must be one of ", paste(allowed, collapse = ", "), call. = FALSE)
    }
    unname(x)
}

.flag <- function(x, name) {
    if (!is.logical(x) || length(x) != 1L || is.na(x) ||
        is.object(x) || !is.null(dim(x))) {
        stop(name, " must be TRUE or FALSE", call. = FALSE)
    }
    unname(x)
}

.whole <- function(x, lower, upper, name) {
    if (!is.numeric(x) || is.object(x) || !is.null(dim(x)) ||
        length(x) != 1L || !is.finite(x) || x != trunc(x) ||
        x < lower || x > upper) {
        stop(name, " must be a whole number between ", lower, " and ", upper,
             call. = FALSE)
    }
    unname(x)
}

.marker <- function(x) {
    if (is.null(x)) return(NA_integer_)
    if (!is.atomic(x) || length(x) != 1L || is.object(x) || !is.null(dim(x))) {
        stop("Supply one placeholder", call. = FALSE)
    }
    if (is.na(x) && !is.nan(x)) return(NA_integer_)
    if (is.character(x)) {
        stripped <- trimws(x, whitespace = "[\\h\\v]")
        if (!nzchar(stripped) || grepl("^\\+?\\p{Nd}+$", stripped, perl = TRUE)) {
            stop("Use a nonempty marker distinct from counts", call. = FALSE)
        }
        return(unname(x))
    }
    .whole(x, -2^53, -1, "placeholder")
}

suppression_policy <- function(..., threshold = 2L, suppress_zero = TRUE,
                               min_values = 2L, known_totals = "both",
                               add_totals = "none", placeholder = NA) {
    if (...length()) stop("Use named policy arguments", call. = FALSE)
    list(
        threshold = as.integer(.whole(threshold, 0, .Machine$integer.max, "threshold")),
        suppress_zero = .flag(suppress_zero, "suppress_zero"),
        min_values = as.integer(.whole(min_values, 2, 100, "min_values")),
        known_totals = .choice(known_totals, names(.axes), "known_totals"),
        add_totals = .choice(add_totals, names(.axes), "add_totals"),
        placeholder = .marker(placeholder)
    )
}
