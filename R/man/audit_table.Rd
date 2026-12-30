\name{audit_table}
\alias{audit_table}
\alias{explain_suppression}
\title{Review an existing redaction or explain a verified result privately}
\usage{
audit_table(table, suppressed_table, ..., policy = suppression_policy(),
            count_columns = NULL, placeholder = policy$placeholder)

explain_suppression(table, ..., policy = suppression_policy(), count_columns = NULL)
}
\arguments{
\item{table}{Original table of non-negative integer counts.}
\item{suppressed_table}{Proposed release, including any requested totals, in the same order.}
\item{...}{Reserved. Name each setting exactly.}
\item{policy}{Settings from \code{suppression_policy()}.}
\item{count_columns}{Columns selected from the original, in release order.}
\item{placeholder}{The marker used in the proposed release.}
}
\description{The audit finds arithmetic bounds under the declared totals. It also
checks whether the engine reproduces the proposed gaps. The explanation runs
full suppression and describes the verified decision. Both results are private.}
\value{A list. The audit reports a status, one-based cell bounds and exposed
sensitive positions. Only \code{verified} means full reproduction. Bounds alone
ignore selection. The explanation reports policy, status and totals of the hidden
cells. An inconclusive operation can raise \code{SearchLimitReached}.}
\examples{
x <- matrix(c(1, 7, 7), 1)
p <- suppression_policy(known_totals = "row")
audit_table(x, matrix(c(NA, 7, 7), 1), policy = p)
explain_suppression(x, policy = p)
}
