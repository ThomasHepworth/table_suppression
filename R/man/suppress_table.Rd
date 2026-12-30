\name{suppress_table}
\alias{suppress_table}
\alias{suppression_policy}
\title{Suppress small counts in an additive table}
\description{
Hide primary counts and check whether a reader could recover hidden values
from the totals, visible counts and selection rule. Create reusable defaults
with \code{suppression_policy()} or set the arguments directly.
}
\usage{
suppress_table(table, ..., suppression = "full",
  threshold = policy$threshold, suppress_zero = policy$suppress_zero,
  min_values = policy$min_values, known_totals = policy$known_totals,
  add_totals = policy$add_totals, count_columns = NULL,
  placeholder = policy$placeholder, output = "same",
  return_report = FALSE, policy = suppression_policy())

suppression_policy(..., threshold = 2L, suppress_zero = TRUE,
  min_values = 2L, known_totals = "both", add_totals = "none",
  placeholder = NA)
}
\arguments{
  \item{table}{A numeric matrix, data frame, list of rows, eager Polars
  data frame or DuckDB-backed table. Supply the body without totals.
  Each selected count must be a whole number between 0 and 2147483647.}
  \item{...}{Must be empty. Use the exact argument names.}
  \item{suppression}{Use \code{"full"} for verification. \code{"primary"}
  produces an unchecked private preview and warns with \code{PrimaryOnlyWarning}.}
  \item{threshold}{Inclusive upper bound for primary counts.}
  \item{suppress_zero}{Include zeros as primaries if true.}
  \item{min_values}{Number of distinct feasible values required for each
  hidden cell, from 2 to 100.}
  \item{known_totals}{Totals available to a reader. Choose \code{"both"},
  \code{"row"}, \code{"column"} or \code{"none"}. A row total sums across
  a row. A column total sums down a column.}
  \item{add_totals}{Totals to append. Same choices as \code{known_totals}.
  Added totals always count as known.}
  \item{count_columns}{Unique column names or one-based positions in
  the desired order. The default selects all columns. Unselected columns
  are omitted from the result. Use positions for lists of rows.}
  \item{placeholder}{A missing value, negative whole number, or nonempty
  text marker distinct from a count. Text converts all values to strings.}
  \item{output}{One of \code{"same"}, \code{"matrix"}, \code{"data.frame"},
  \code{"list"}, \code{"polars"} or \code{"duckdb"}. The last two use
  the optional packages \pkg{polars} and \pkg{duckplyr}.}
  \item{return_report}{If true, return a list with \code{table} and
  \code{report}. Keep the report private.}
  \item{policy}{A list from \code{suppression_policy()}. Explicit settings
  override the defaults for one call.}
}
\details{
The engine minimises the number of hidden cells, then their sum, then
positions in row-major order. The selected grid can contain at most one
million cells. Verification can stop earlier if a search limit is reached.

Use only public row and column names. Use a stable order for database
inputs. The table is materialised in memory. Data frame subclasses are
returned as base data frames. DuckDB output is a duckplyr data frame.
Lists contain one unnamed vector per row. Only matrix and data frame
outputs preserve row names.

Review linked tables, other publications and any additional constraints
separately. The check covers a single table and the declared totals.
}
\value{
\code{suppression_policy()} returns a named list of defaults.
\code{suppress_table()} returns the requested table or a list containing
it and a private report. The report includes the status, settings,
original dimensions, selected columns and hidden cell count.
A failed full check raises \code{UnsafeTable} with a private \code{report}
field and no output table. \code{SearchLimitReached} inherits from
\code{UnsafeTable} and indicates an inconclusive check.
}
\examples{
counts <- data.frame(A = c(5, 2, 1), B = c(1, 9, 5), C = c(25, 4, 3))
suppress_table(counts, add_totals = "both", placeholder = "[c]")

rules <- suppression_policy(known_totals = "row")
suppress_table(matrix(c(1, 2, 2, 3), 1), policy = rules, min_values = 3)
}
