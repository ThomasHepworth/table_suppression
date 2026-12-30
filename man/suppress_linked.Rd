\name{suppress_linked}
\alias{suppress_linked}
\title{Experimental suppression of small linked count grids}
\usage{
suppress_linked(tables, links, ..., policy = suppression_policy(), output = "same")
}
\arguments{
\item{tables}{An ordered list of two or more complete count grids without totals.}
\item{links}{One matching grid of positive integer IDs per input. Reuse an ID
only for the same count in different tables. Supply in the same order.}
\item{...}{Reserved. Name each further argument exactly.}
\item{policy}{One policy from \code{suppression_policy()} for every table.
At least one set of row or column totals must be known or added.}
\item{output}{Output format as for \code{suppress_table()}.}
}
\description{Checks shared counts and all declared totals jointly. Every displayed
gap and each occurrence of its value counts towards the two optimisation goals.
For method evaluation only. Does not infer links, subtotals or earlier releases.}
\value{An ordered list of all output tables. A refusal or search limit raises an
error without returning any tables. Limited to 12 distinct IDs and 64 body
positions, with additional work and memory bounds.}
\examples{
x <- list(matrix(c(1,5),1), matrix(c(1,7),1))
links <- list(matrix(c(1,2),1), matrix(c(1,3),1))
suppress_linked(x, links, policy = suppression_policy(known_totals = "row"))
}
