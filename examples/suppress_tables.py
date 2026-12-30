"""Run from the repository root with the Python package installed.

The counts are invented. Keep real source tables, reports and previews private.
The first three examples work with just table_suppress. The last section uses
pandas, Polars and DuckDB if you have them installed.
"""

from importlib.util import find_spec

from table_suppress import SuppressionPolicy, TableSuppression, UnsafeTable


def show(title, rows):
    print(f"\n{title}")
    for row in rows:
        print("  ".join(f"{str(value):>6}" for value in row))


def workforce():
    # Rows are teams. Columns are three roles. Leave totals out of the input.
    counts = [[5, 1, 25], [2, 9, 4], [1, 5, 3]]
    policy = SuppressionPolicy(threshold=2, add_totals="both", placeholder="[c]")
    table = TableSuppression(counts, policy=policy)
    show("Original counts (private)", table.table)

    # Hiding just the 2 in the middle row would leave 15 - 9 - 4 = 2.
    # Full suppression also hides the 9, and checks the column totals.
    public = table.suppress()
    show("Counts with row and column totals", public)
    report = table.explain()
    print(f"Hidden by the threshold rule: {report['primary_cells']}")
    print(f"Extra counts hidden to protect the totals: {report['additional_cells']}")
    assert table.audit(public)["status"] == "verified"
    assert table.table == counts
    return policy


def single_row():
    # Suppose the total of 8 was published elsewhere. The default requires
    # two possible values per gap. A stricter rule also hides the final 3.
    table = TableSuppression([[1, 2, 2, 3]], known_totals="row", placeholder="[c]")
    show("Two possible values required", table.suppress())
    show("Three possible values required", table.suppress(min_values=3))


def impossible_release():
    # The published total of zero fixes both counts, even with both hidden.
    table = TableSuppression([[0, 0]], known_totals="row")
    try:
        table.suppress()
    except UnsafeTable:
        print("\nWithhold this table. The known total reveals both zeros.")
    else:
        raise AssertionError("A zero row total leaves no uncertainty")


def named_columns(policy):
    # Select only the counts. The area names are a private input column.
    data = {
        "area": ["North", "Central", "South"],
        "A": [5, 2, 1],
        "B": [1, 9, 5],
        "C": [25, 4, 3],
    }
    if find_spec("pandas"):
        import pandas as pd

        frame = pd.DataFrame(data)
        table = TableSuppression(frame, count_columns=["A", "B", "C"], policy=policy)
        print("\npandas output\n", table.suppress())
    if find_spec("polars"):
        import polars as pl

        table = TableSuppression(
            pl.DataFrame(data), count_columns=["A", "B", "C"], policy=policy
        )
        show("Polars input, list output", table.suppress(output="list"))
    if find_spec("duckdb"):
        import duckdb

        relation = duckdb.sql(
            "FROM (VALUES (5, 1, 25), (2, 9, 4), (1, 5, 3)) AS t(A, B, C)"
        )
        table = TableSuppression(relation, policy=policy)
        show("DuckDB output", table.suppress().fetchall())


if __name__ == "__main__":
    settings = workforce()
    single_row()
    impossible_release()
    named_columns(settings)
