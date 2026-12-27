"""Private C ABI shared with the Rust engine."""
import ctypes as ct
from functools import lru_cache
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path


class UnsafeTable(ValueError):
    """The requested protection could not be verified."""


class SearchLimitReached(UnsafeTable):
    """The search ended without a conclusion."""


@lru_cache(maxsize=1)
def _binding():
    for suffix in EXTENSION_SUFFIXES:
        path = Path(__file__).with_name("_engine" + suffix)
        if path.is_file():
            fn = ct.CDLL(str(path)).ts_v1
            fn.argtypes = [ct.POINTER(ct.c_int32)] * 4
            fn.restype = None
            return fn
    raise ImportError("Install tablesuppress with its native engine")


def _mask(rows, axes, threshold, zero, minimum, preview):
    r, c = len(rows), len(rows[0])
    n = r * c
    config = (ct.c_int32 * 8)(n, r, c, axes, threshold, zero, minimum, preview)
    data = (ct.c_int32 * n)(*(x for row in rows for x in row))
    hidden, status = (ct.c_int32 * n)(), ct.c_int32(-1)
    _binding()(config, data, hidden, ct.byref(status))
    if status.value == 2:
        raise UnsafeTable("Insufficient alternative values under this policy")
    if status.value == 3:
        raise SearchLimitReached("Table size or verification budget exceeded")
    if status.value:
        raise RuntimeError("The suppression engine failed")
    return tuple(bool(v) for v in hidden)
