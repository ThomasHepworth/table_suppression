"""Optional table backends. The native engine only sees integer rows."""
import sys
from copy import deepcopy
from importlib import import_module


def _is_instance(obj, module, name):
    # A frame's library is already loaded. Don't import other backends to identify it.
    return isinstance(obj, getattr(sys.modules.get(module), name, ()))


def _backend(output, source):
    if output == "same":
        output = source
    if output == "list":
        return output
    if output not in ("pandas", "polars", "duckdb"):
        raise ValueError("output must be 'same', 'list', 'pandas', 'polars' or 'duckdb'")
    try:
        import_module(output)
    except ModuleNotFoundError as error:
        if error.name != output:
            raise
        raise ImportError(f"Install table_suppress[{output}] to use this output") from error
    return output


def _check_names(names, backend):
    if any(not name or "\x00" in name for name in names):
        raise ValueError("Use nonempty column names without null characters")
    keys = [name.casefold() for name in names] if backend == "duckdb" else names
    if len(set(keys)) != len(keys):
        raise ValueError(f"Column names must be unique for {backend}")


def _relation(rows, names, types):
    import duckdb as db

    # Bind typed column vectors, including entirely suppressed columns. Neither
    # names nor values become SQL text. Never refer back to the source query.
    expressions = []
    for values, name, dtype in zip(zip(*rows), names, types):
        vector = db.ConstantExpression(list(values)).cast(db.list_type(dtype))
        expressions.append(db.FunctionExpression("unnest", vector).alias(name))
    return db.values([1]).select(*expressions)


class _Input:
    """Snapshot of the private input, kept separate from public output rows."""

    def __init__(self, table, count_columns):
        self.index = None
        if _is_instance(table, "pandas", "DataFrame"):
            self.kind = "pandas"
            if (not table.columns.is_unique or not table.index.is_unique
                    or table.columns.nlevels != 1 or table.index.nlevels != 1):
                raise ValueError("Use unique, single-level labels")
            self._data = table.copy(deep=True)
            self.index = table.index.copy(deep=True)
            self.labels = tuple(table.columns)
        elif _is_instance(table, "polars", "DataFrame"):
            self.kind = "polars"
            self._data = table.clone()
            self.labels = tuple(table.columns)
        elif _is_instance(table, "polars", "LazyFrame"):
            raise TypeError("Collect the Polars LazyFrame before suppression")
        elif _is_instance(table, "duckdb", "DuckDBPyConnection"):
            raise TypeError("Pass a DuckDB relation from con.sql(...) or con.table(...)")
        elif _is_instance(table, "duckdb", "DuckDBPyRelation"):
            self.kind = "duckdb"
            self.labels = tuple(table.columns)
            _check_names(self.labels, self.kind)
            self._types = table.types
        else:
            if isinstance(table, (str, bytes, dict)) or hasattr(table, "columns"):
                raise TypeError("Expected rows, a DataFrame or a DuckDB relation")
            self.kind = "list"
            self._data = deepcopy([list(row) for row in table])
            self.labels = tuple(range(len(self._data[0]))) if self._data else ()

        if isinstance(count_columns, (str, bytes)):
            raise ValueError("Supply a sequence of count columns")
        self.columns = self.labels if count_columns is None else tuple(count_columns)
        if not self.columns or len(set(self.columns)) != len(self.columns):
            raise ValueError("Count columns must be nonempty and unique")
        positions = {label: i for i, label in enumerate(self.labels)}
        if any(k not in positions for k in self.columns):
            raise ValueError("Unknown count column")
        self.positions = [positions[k] for k in self.columns]
        max_rows = 1_000_000 // len(self.columns)
        if self.kind == "duckdb":
            # Read once, even for volatile expressions. Never truncate a release.
            self._data = table.limit(max_rows + 1).fetchall()
        if not 1 <= len(self._data) <= max_rows:
            raise ValueError("Expected 1 to 1,000,000 selected cells")

    def original(self):
        if self.kind == "duckdb":
            return _relation(self._data, self.labels, self._types)
        if self.kind == "polars":
            return self._data.clone()
        return deepcopy(self._data)

    def records(self):
        if self.kind == "pandas":
            return self._data.itertuples(index=False, name=None)
        if self.kind == "polars":
            return self._data.iter_rows()
        return iter(self._data)

    def display(self):
        if self.kind == "pandas":
            return self._data.to_string(max_rows=8, max_cols=8, max_colwidth=28)
        if self.kind == "polars":
            return str(self._data.head(8))
        lines = self._data[:8]
        if self.kind == "duckdb":
            lines = [self.labels, *lines]
        lines = [[str(x)[:28] for x in row[:8]] for row in lines]
        widths = [max(map(len, col)) for col in zip(*lines)]
        body = "\n".join("  ".join(v.rjust(w) for v, w in zip(row, widths))
                         + ("  …" if len(self.labels) > 8 else "") for row in lines)
        return body + ("\n…" if len(self._data) > 8 else "")

    def output_labels(self, backend, add):
        if backend == "list":
            return None, None
        names = list(self.columns)
        if self.kind == "list":
            names = [f"column_{i}" for i in self.positions]
        if add & 1:
            if "Total" in names:
                raise ValueError("A generated total would duplicate a label")
            names.append("Total")
        if backend != "pandas":
            names = [str(name) for name in names]
            _check_names(names, backend)
            return names, None
        index = self.index
        if add & 2:
            if index is None:
                index = [*range(len(self._data)), "Total"]
            elif "Total" in index:
                raise ValueError("A generated total would duplicate a label")
            else:
                index = index.insert(len(index), "Total")
        return names, index


def _render(rows, backend, names, index, text):
    """Only receive already masked rows and the requested public labels."""
    if backend == "list":
        return [row.copy() for row in rows]
    if backend == "pandas":
        import pandas as pd
        return pd.DataFrame(rows, index=deepcopy(index), columns=names,
                            dtype="string" if text else "Int64")
    if backend == "polars":
        import polars as pl
        dtype = pl.String if text else pl.Int64
        return pl.DataFrame(rows, schema=[(name, dtype) for name in names], orient="row")
    dtype = "VARCHAR" if text else "BIGINT"
    return _relation(rows, names, [dtype] * len(names))
