"""Primary and complementary suppression of statistical count tables."""
from ._table import (
    NoVerifiedResult,
    PrimaryOnlyWarning,
    SearchLimitReached,
    TableSuppression,
    UnsafeTable,
)

__all__ = [
    "TableSuppression", "PrimaryOnlyWarning", "UnsafeTable",
    "SearchLimitReached", "NoVerifiedResult",
]
