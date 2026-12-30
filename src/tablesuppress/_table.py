"""User-facing policy, presentation and result state."""
import warnings
from copy import deepcopy
from dataclasses import asdict, dataclass
from html import escape
from numbers import Integral
from types import MappingProxyType

from ._adapters import _backend, _Input, _render
from ._native import SearchLimitReached, UnsafeTable, _bounds, _mask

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


@dataclass(frozen=True, kw_only=True)
class SuppressionPolicy:
    """Immutable settings that can be shared by independent tables."""

    threshold: int = 2
    suppress_zero: bool = True
    min_values: int = 2
    known_totals: str = "both"
    add_totals: str = "none"
    placeholder: str | int | None = None

    def __post_init__(self):
        for key, value in _policy(**asdict(self)).items():
            object.__setattr__(self, key, value)


def _totals(body, add):
    rows = [list(row) for row in body]
    if add & 1:
        for row in rows:
            row.append(sum(row))
    if add & 2:
        rows.append([sum(col) for col in zip(*rows)])
    return rows


def _primary(value, opts):
    return value <= opts["threshold"] and (opts["suppress_zero"] or value > 0)


def _matches(value, marker, backend):
    if marker is None:
        if backend == "pandas":
            import pandas as pd
            return bool(pd.isna(value))
        return value is None
    return value is not None and bool(value == marker)


class TableSuppression:
    """Take a private snapshot of one table of nonnegative integer counts.

    The threshold is inclusive. Row totals sum across each row. Column
    totals sum down each column. The original is visible in repr().
    """

    def __init__(self, table, *, threshold=_UNSET, suppress_zero=_UNSET, min_values=_UNSET,
                 known_totals=_UNSET, add_totals=_UNSET, count_columns=None,
                 placeholder=_UNSET, policy=None):
        if policy is not None and not isinstance(policy, SuppressionPolicy):
            raise TypeError("Use a SuppressionPolicy")
        overrides = dict(threshold=threshold, suppress_zero=suppress_zero, min_values=min_values,
                         known_totals=known_totals, add_totals=add_totals, placeholder=placeholder)
        defaults = asdict(policy or SuppressionPolicy())
        defaults.update({k: v for k, v in overrides.items() if v is not _UNSET})
        self._defaults = _policy(**defaults)
        self._result = None
        self._report = {"status": "not_run"}
        self._source = _Input(table, count_columns)
        self._columns = self._source.columns
        labels = self._source.labels
        indices = self._source.positions
        records = self._source.records()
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
        return self._source.original()

    @property
    def suppressed(self):
        """Copy of the latest full result, if available."""
        if self._result is None:
            raise NoVerifiedResult("Run full suppression successfully first")
        return _render(*self._result)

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
        return header + "\n" + self._source.display()

    def _repr_html_(self):
        return "<pre>" + escape(repr(self)) + "</pre>"

    def suppress(self, *, suppression="full", threshold=_UNSET,
                 suppress_zero=_UNSET, min_values=_UNSET, known_totals=_UNSET,
                 add_totals=_UNSET, placeholder=_UNSET, output="same"):
        """Return a fresh table. Overrides apply to this call only.

        output defaults to the input format. Choose "list", "pandas",
        "polars" or "duckdb" to change it.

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
        backend = _backend(output, self._source.kind)
        names, index = self._source.output_labels(backend, add)
        rows = _totals(self._rows, add)
        self._report.update(policy=opts, suppression=suppression, output=backend)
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
        if not preview:
            flat = [value for row in self._rows for value in row]
            primary = sum(_primary(value, opts) for value in flat)
            self._report.update(primary_cells=primary, additional_cells=sum(mask) - primary,
                                hidden_sum=sum(v for v, h in zip(flat, mask) if h))
        for k, hide in enumerate(mask):
            if hide:
                i, j = divmod(k, len(self._columns))
                rows[i][j] = marker
        text = isinstance(marker, str)
        if text:
            rows = [[str(x) for x in row] for row in rows]
        public = (rows, backend, names, index, text)
        result = _render(*public)
        self._report.update(status="preview" if preview else "verified",
                            hidden_cells=sum(mask))
        if not preview:
            self._result = public
        return result

    def explain(self):
        """Return a private decision summary for the latest verified result."""
        if self._result is None:
            raise NoVerifiedResult("Run full suppression successfully first")
        return self.report

    def walkthrough(self):
        """Generate a standalone, private HTML summary. Never publish this file."""
        from ._walkthrough import _html

        report = self.explain()
        opts = report["policy"]
        public = self._result[0]
        primary, gaps = [], []
        for i, row in enumerate(self._rows):
            for j, value in enumerate(row):
                primary.append(_primary(value, opts))
                gaps.append(public[i][j] == opts["placeholder"])
        return _html(self._rows, gaps, report, primary)

    def audit(self, suppressed_table, *, placeholder=_UNSET):
        """Privately check a candidate against this original and its constructor settings.

        Return one-based positions and arithmetic bounds, plus the separate outcome
        of reproducing the full decision. Never update the last release.
        """
        opts = self._defaults.copy()
        if placeholder is not _UNSET:
            opts["placeholder"] = placeholder
        opts = _policy(**opts)
        candidate = _Input(suppressed_table, None)
        marker = opts["placeholder"]
        add = _AXES[opts["add_totals"]]
        axes = add | _AXES[opts["known_totals"]]
        original = _totals(self._rows, add)
        values = list(candidate.records())
        if len(values) != len(original) or any(len(row) != len(original[0]) for row in values):
            raise ValueError("Candidate shape must match the selected counts and requested totals")
        nr, nc = len(self._rows), len(self._columns)
        mask, exposed = [], []
        for i, row in enumerate(values):
            for j, value in enumerate(row):
                count = original[i][j]
                body = i < nr and j < nc
                gap = _matches(value, marker, candidate.kind)
                if gap and not body:
                    raise ValueError("An added total cannot be hidden")
                if not gap:
                    if isinstance(value, str):
                        matches = value == str(count)
                    elif isinstance(value, float):
                        matches = value.is_integer() and value == count
                    else:
                        matches = _integer(value, high=2**53) == count
                    if not matches:
                        raise ValueError("A visible count or total differs from the source")
                    if _primary(count, opts):
                        exposed.append((i + 1, j + 1))
                if body:
                    mask.append(gap)
        bounds = _bounds(self._rows, mask, axes)
        cells = []
        for k, (low, high) in enumerate(bounds):
            if mask[k]:
                cells.append(dict(row=k // nc + 1, column=k % nc + 1,
                                  minimum=low, maximum=high))
        if exposed or any(c["maximum"] - c["minimum"] + 1 < opts["min_values"] for c in cells):
            status = "unsafe"
        else:
            try:
                chosen = _mask(self._rows, axes, opts["threshold"], opts["suppress_zero"],
                               opts["min_values"], False)
                status = "verified" if tuple(mask) == chosen else "arithmetic_only"
            except SearchLimitReached:
                status = "limit"
            except UnsafeTable:
                status = "unverified"
        return dict(status=status, cells=cells, exposed=exposed)
