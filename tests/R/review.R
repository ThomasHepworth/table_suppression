library(tablesuppress)
p <- suppression_policy(add_totals = "both", placeholder = "[c]")
x <- matrix(c(5, 1, 25, 2, 9, 4, 1, 5, 3), 3, byrow = TRUE)
public <- suppress_table(x, policy = p)
review <- explain_suppression(x, policy = p)
stopifnot(review$primary_cells == 3, review$additional_cells == 3, review$hidden_sum == 23,
          review$hidden_cells == 6, audit_table(x, public, policy = p)$status == "verified")
public[4, 4] <- "54"
stopifnot(inherits(try(audit_table(x, public, policy = p), silent = TRUE), "try-error"))
y <- matrix(c(1, 7, 7), 1)
rows <- suppression_policy(known_totals = "row")
other <- audit_table(y, matrix(c(NA, 7, NA), 1), policy = rows)
fixed <- audit_table(y, matrix(c(NA, 7, 7), 1), policy = rows)
stopifnot(other$status == "arithmetic_only", all(other$cells$minimum == 0),
          all(other$cells$maximum == 8), fixed$status == "unsafe",
          fixed$cells$minimum == 1, fixed$cells$maximum == 1,
          nrow(audit_table(y, y, policy = rows)$exposed) == 1)
z <- matrix(c(1, 7, 5, 2), 2, byrow = TRUE)
joint <- audit_table(z, matrix(NA, 2, 2))
stopifnot(joint$status == "verified",
          all(joint$cells$minimum == c(0, 2, 0, 1)),
          all(joint$cells$maximum == c(6, 8, 6, 7)))
