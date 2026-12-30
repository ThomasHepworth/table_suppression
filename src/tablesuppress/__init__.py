"""Primary and complementary suppression of statistical count tables."""
from ._table import (
    NoVerifiedResult,
    PrimaryOnlyWarning,
    SearchLimitReached,
    SuppressionPolicy,
    TableSuppression,
    UnsafeTable,
)

__all__ = [
    "SuppressionPolicy", "TableSuppression", "PrimaryOnlyWarning", "UnsafeTable",
    "SearchLimitReached", "NoVerifiedResult",
]
