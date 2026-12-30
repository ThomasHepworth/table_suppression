"""Bounded joint suppression for small, explicitly linked count grids."""
from dataclasses import asdict

from ._adapters import _backend, _render
from ._native import UnsafeTable, _linked_mask
from ._table import _AXES, SuppressionPolicy, TableSuppression, _primary, _totals


class LinkedTables:
    """Use the same positive integer ID for each occurrence of a shared count.

    Supply one ID grid per table, without margins. Identifiers describe
    the relationship explicitly. Equal numerical counts do not imply a link.
    """

    def __init__(self, tables, *, links, policy=None):
        if policy is not None and not isinstance(policy, SuppressionPolicy):
            raise TypeError("Use a SuppressionPolicy")
        self._policy = asdict(policy or SuppressionPolicy())
        self._tables = [TableSuppression(x) for x in tables]
        maps = [TableSuppression(grid) for grid in links]
        if len(maps) != len(self._tables) or len(maps) < 2:
            raise ValueError("Supply at least two tables and one ID grid per table")
        self._ids = []
        seen = {}
        for table, grid in zip(self._tables, maps):
            if grid.shape != table.shape:
                raise ValueError("ID grids must have exactly the same shape as the inputs")
            local = set()
            for row, ids in zip(table._rows, grid._rows):
                for value, key in zip(row, ids):
                    if key == 0 or key in local:
                        raise ValueError("Use unique positive IDs within a table")
                    if seen.setdefault(key, value) != value:
                        raise ValueError("Shared IDs must refer to equal counts")
                    local.add(key)
                    self._ids.append(key)
        if len(seen) == len(self._ids):
            raise ValueError("Expected at least one shared ID")

    def suppress(self, *, output="same"):
        """Return all tables in input order or raise, with no partial release."""
        p = self._policy
        add = _AXES[p["add_totals"]]
        axes = add | _AXES[p["known_totals"]]
        if not axes:
            raise ValueError("Linked tables need a complete set of row or column totals")
        grids = [t._rows for t in self._tables]
        mask = _linked_mask(grids, self._ids, axes, p["threshold"], p["suppress_zero"],
                            p["min_values"])
        public = []
        it = iter(mask)
        for t in self._tables:
            backend = _backend(output, t._source.kind)
            names, index = t._source.output_labels(backend, add)
            rows = _totals(t._rows, add)
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    if i >= t.shape[0] or j >= t.shape[1]:
                        if _primary(value, p):
                            raise UnsafeTable("A requested linked total is itself sensitive")
                    elif next(it):
                        row[j] = p["placeholder"]
            text = isinstance(p["placeholder"], str)
            if text:
                rows = [[str(x) for x in row] for row in rows]
            public.append(_render(rows, backend, names, index, text))
        return public
