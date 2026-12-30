library(tablesuppress)
grids <- function(...) lapply(list(...), matrix, nrow = 1)
p <- suppression_policy(known_totals = "row")
check_error <- function(x, type) {
    e <- tryCatch(x, error = identity)
    stopifnot(inherits(e, type), is.null(e$table))
}
subsets <- grids(c(2,1,2), c(1,2))
for (x in subsets) stopifnot(all(is.na(suppress_table(x, policy = p))))
check_error(suppress_linked(subsets, grids(1:3,2:3), policy = p), "UnsafeTable")
linked <- grids(c(1,2,3), c(1,2,4))
x <- grids(c(1,6,4), c(1,6,7))
stopifnot(identical(suppress_linked(x, linked, policy = p),
                    grids(c(NA,6L,NA), c(NA,6L,NA))))
tie <- grids(c(1,6,4), c(1,6,8))
stopifnot(identical(suppress_linked(tie, linked, policy = p),
                    grids(c(NA,NA,4L), c(NA,NA,8L))))
policy <- suppression_policy(known_totals = "row", add_totals = "row", placeholder = "~")
out <- suppress_linked(x, linked, policy = policy, output = "list")
stopifnot(identical(out[[2]][[1]], c("~","6","~","14")))
check_error(suppress_linked(grids(c(1,600000), c(1,600000)),
                            grids(1:2, c(1,3)), policy = p), "SearchLimitReached")
check_error(suppress_linked(x, grids(1:3, c(1,2,2)), policy = p), "error")
check_error(suppress_linked(x, grids(1:3, c(1,3,4)), policy = p), "error")
