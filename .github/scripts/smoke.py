"""Run in a fresh environment with only the release wheel installed."""

import subprocess
import sys
from importlib.metadata import distribution
from platform import machine

from tablesuppress import TableSuppression, UnsafeTable

if sys.platform == "darwin":
    package = distribution("tablesuppress")
    lib = package.locate_file("tablesuppress/_engine.so")
    arch = subprocess.check_output(["lipo", "-archs", lib], text=True).strip()
    assert arch == machine()
    tags = [line for line in package.read_text("WHEEL").splitlines() if line.startswith("Tag:")]
    assert len(tags) == 1 and tags[0].endswith("_" + arch), (tags, arch)

table = TableSuppression([[5, 1, 25], [2, 9, 4], [1, 5, 3]], add_totals="both")
assert table.suppress() == [
    [None, None, 25, 31],
    [None, None, 4, 15],
    [None, None, 3, 9],
    [8, 15, 32, 55],
]
assert table.report["hidden_cells"] == 6

try:
    TableSuppression([[1]]).suppress()
except UnsafeTable:
    pass
else:
    raise AssertionError("A recoverable count was released")
