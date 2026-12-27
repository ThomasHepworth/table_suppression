"""User-facing policy, presentation and result state."""
from copy import deepcopy
from html import escape
from numbers import Integral
from types import MappingProxyType
import warnings

from ._native import SearchLimitReached, UnsafeTable, _mask

_UNSET = object()
_AXES = {"none": 0, "row": 1, "column": 2, "both": 3}


class NoVerifiedResult(RuntimeError):
    """The latest call did not produce a verified table."""


class PrimaryOnlyWarning(UserWarning):
    """A threshold-only preview can reveal the hidden counts."""


def _integer(x, low=0, high=2**31 - 1):
    if isinstance(x, bool) or not isinstance(x, Integral) or not low <= x <= high:
        raise ValueError(f"Expected an integer from {low} to {high}")
    return int(x)


def _policy(threshold, suppress_zero, min_values, known_totals, add_totals, placeholder):
    if type(suppress_zero) is not bool:
        raise ValueError("suppress_zero must be a boolean")
    if known_totals not in _AXES or add_totals not in _AXES:
        raise ValueError("Totals must be 'row', 'column', 'both' or 'none'")
    if isinstance(placeholder, str):
        if not placeholder.strip() or placeholder.strip().lstrip("+").isdecimal():
            raise ValueError("Use a nonempty marker distinct from counts")
    elif placeholder is not None:
        placeholder = _integer(placeholder, -(2**63), -1)
    return dict(
        threshold=_integer(threshold), suppress_zero=suppress_zero,
        min_values=_integer(min_values, 2, 100), known_totals=known_totals,
        add_totals=add_totals, placeholder=placeholder,
    )


class TableSuppression:
    """Take a private snapshot of one table of nonnegative integer counts.

    The threshold is inclusive. Row totals sum across each row. Column
    totals sum down each column. The original is visible in repr().
    """

    def __init__(self, table, *, threshold=2, suppress_zero=True, min_values=2,
                 known_totals="both", add_totals="none", count_columns=None,
                 placeholder=None):
        self._defaults = _policy(threshold, suppress_zero, min_values,
                                 known_totals, add_totals, placeholder)
        self._result = None
        self._report = {"status": "not_run"}
        self._frame = hasattr(table, "itertuples") and hasattr(table, "columns")
        if self._frame:
            import pandas as pd
            if not isinstance(table, pd.DataFrame):
                raise TypeError("Expected a pandas DataFrame")
            if (not table.columns.is_unique or not table.index.is_unique
                    or table.columns.nlevels != 1 or table.index.nlevels != 1):
                raise ValueError("Use unique, single-level labels")
            self._original = table.copy(deep=True)
            labels = tuple(table.columns)
            records = self._original.itertuples(index=False, name=None)
            self._index = table.index.copy(deep=True)
        else:
            if isinstance(table, (str, bytes, dict)):
                raise TypeError("Expected a rectangular sequence of rows")
            self._original = deepcopy([list(row) for row in table])
            labels = tuple(range(len(self._original[0]))) if self._original else ()
            records = self._original
        if isinstance(count_columns, (str, bytes)):
            raise ValueError("Supply a sequence of count columns")
        self._columns = labels if count_columns is None else tuple(count_columns)
        if not self._columns or len(set(self._columns)) != len(self._columns):
            raise ValueError("Count columns must be nonempty and unique")
        positions = {label: i for i, label in enumerate(labels)}
        if any(k not in positions for k in self._columns):
            raise ValueError("Unknown count column")
        indices = [positions[k] for k in self._columns]
        if not len(self._original) or len(self._original)*len(indices) > 1_000_000:
            raise ValueError("Expected 1 to 1,000,000 selected cells")
        rows = []
        for row in records:
            if len(row) != len(labels):
                raise ValueError("Ragged input")
            rows.append(tuple(_integer(row[i]) for i in indices))
        self._rows = tuple(rows)
        self._shape = (len(rows), len(labels))

    @property
    def table(self):
        """Copy of the original, including unselected fields."""
        return deepcopy(self._original)

    @property
    def suppressed(self):
        """Copy of the latest full result, if available."""
        if self._result is None:
            raise NoVerifiedResult("Run full suppression successfully first")
        return deepcopy(self._result)

    @property
    def shape(self):
        return self._shape

    @property
    def count_columns(self):
        return self._columns

    @property
    def policy(self):
        return MappingProxyType(self._defaults)

    @property
    def report(self):
        """Private information about the last attempt."""
        return deepcopy(self._report)

    def __repr__(self):
        r, c = self.shape
        header = f"TableSuppression · PRIVATE ORIGINAL · {r} × {c}"
        if self._frame:
            body = self._original.to_string(max_rows=8, max_cols=8, max_colwidth=28)
        else:
            lines = [[str(x)[:28] for x in row[:8]] for row in self._original[:8]]
            widths = [max(map(len, col)) for col in zip(*lines)]
            body = "\n".join("  ".join(v.rjust(w) for v, w in zip(row, widths))
                             + ("  …" if c > 8 else "") for row in lines)
            if r > 8:
                body += "\n…"
        return header + "\n" + body

    def _repr_html_(self):
        return "<pre>" + escape(repr(self)) + "</pre>"

    def suppress(self, *, suppression="full", threshold=_UNSET,
                 suppress_zero=_UNSET, min_values=_UNSET, known_totals=_UNSET,
                 add_totals=_UNSET, placeholder=_UNSET):
        """Return a fresh table. Overrides apply to this call only.

        suppression="primary" returns an unverified preview. A full call
        raises UnsafeTable if the engine cannot certify the result.
        """
        self._result = None
        self._report = {"status": "invalid"}
        if suppression not in ("primary", "full"):
            raise ValueError("Use 'primary' or 'full'")
        overrides = dict(threshold=threshold, suppress_zero=suppress_zero,
                         min_values=min_values, known_totals=known_totals,
                         add_totals=add_totals, placeholder=placeholder)
        opts = _policy(**{k: self._defaults[k] if v is _UNSET else v
                          for k, v in overrides.items()})
        preview = suppression == "primary"
        if preview:
            warnings.warn("Primary only. Totals may reveal hidden counts.",
                          PrimaryOnlyWarning, stacklevel=2)
        add = _AXES[opts["add_totals"]]
        axes = add | _AXES[opts["known_totals"]]
        if self._frame and ((add & 1 and "Total" in self._columns)
                            or (add & 2 and "Total" in self._index)):
            raise ValueError("A generated total would duplicate a label")
        rows = [list(row) for row in self._rows]
        if add & 1:
            for row in rows:
                row.append(sum(row))
        if add & 2:
            rows.append([sum(col) for col in zip(*rows)])
        self._report.update(policy=opts, suppression=suppression)
        try:
            if not preview:
                for i, row in enumerate(rows):
                    for j, v in enumerate(row):
                        if i >= len(self._rows) or j >= len(self._columns):
                            if v <= opts["threshold"] and (v or opts["suppress_zero"]):
                                raise UnsafeTable("A requested total is itself sensitive")
            mask = _mask(self._rows, axes, opts["threshold"], opts["suppress_zero"],
                         opts["min_values"], preview)
        except SearchLimitReached:
            self._report["status"] = "limit"
            raise
        except UnsafeTable:
            self._report["status"] = "refused"
            raise
        marker = opts["placeholder"]
        for k, hide in enumerate(mask):
            if hide:
                i, j = divmod(k, len(self._columns))
                rows[i][j] = marker
        text = isinstance(marker, str)
        if text:
            rows = [[str(x) for x in row] for row in rows]
        result = rows
        if self._frame:
            import pandas as pd
            index = self._index.copy(deep=True)
            if add & 2:
                index = index.insert(len(index), "Total")
            columns = list(self._columns) + (["Total"] if add & 1 else [])
            result = pd.DataFrame(rows, index=index, columns=columns,
                                  dtype="string" if text else "Int64")
        self._report.update(status="preview" if preview else "verified",
                            hidden_cells=sum(mask))
        if not preview:
            self._result = deepcopy(result)
        return result
