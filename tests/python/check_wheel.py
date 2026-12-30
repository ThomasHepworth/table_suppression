"""Run in a fresh environment with only the release wheel installed."""

import subprocess
import sys
from importlib.metadata import distribution
from platform import machine
from shutil import which

from table_suppress import SuppressionPolicy, TableSuppression, UnsafeTable
from table_suppress.experimental import LinkedTables

assert which("rustc") is None and which("cargo") is None
package = distribution("table_suppress")
suffix = ".pyd" if sys.platform == "win32" else ".so"
lib = package.locate_file("table_suppress/_engine" + suffix)
assert lib.is_file(), lib
if sys.platform == "darwin":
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

assert table.audit(table.suppressed)["status"] == "verified"
assert table.explain()["hidden_sum"] == 23
assert "PRIVATE REVIEW" in table.walkthrough()
policy = SuppressionPolicy(known_totals="row")
group = LinkedTables([[[1, 6, 4]], [[1, 6, 7]]], links=[[[1, 2, 3]], [[1, 2, 4]]], policy=policy)
assert group.suppress() == [[[None, 6, None]], [[None, 6, None]]]
