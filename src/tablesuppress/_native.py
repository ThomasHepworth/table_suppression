"""Private C ABI shared with the Rust engine."""
import ctypes as ct
import os
from functools import lru_cache
from pathlib import Path


class UnsafeTable(ValueError):
    """The requested protection could not be verified."""


class SearchLimitReached(UnsafeTable):
    """The search ended without a conclusion."""


@lru_cache(maxsize=None)
def _binding(name="ts_v1", arity=4):
    # Match RustBuild.get_ext_filename exactly, including after upgrading
    # from development builds with a CPython-specific suffix.
    path = Path(__file__).with_name("_engine.pyd" if os.name == "nt" else "_engine.so")
    if path.is_file():
        fn = getattr(ct.CDLL(str(path)), name)
        fn.argtypes = [ct.POINTER(ct.c_int32)] * arity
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
    _check(status.value)
    return tuple(bool(v) for v in hidden)


def _check(status):
    if status == 1:
        raise ValueError("Invalid engine inputs or link identifiers")
    if status == 2:
        raise UnsafeTable("Insufficient alternative values under this policy")
    if status == 3:
        raise SearchLimitReached("Table size or verification budget exceeded")
    if status:
        raise RuntimeError("The suppression engine failed")

def _bounds(rows, mask, axes):
    n = len(mask)
    config = (ct.c_int32 * 8)(n, len(rows), len(rows[0]), axes, 0, 1, 2, 0)
    data = (ct.c_int32 * n)(*(x for row in rows for x in row))
    gaps = (ct.c_int32 * n)(*mask)
    out, status = (ct.c_int32 * (2 * n))(), ct.c_int32(-1)
    _binding("ts_audit_v1", 5)(config, data, gaps, out, ct.byref(status))
    _check(status.value)
    return list(zip(out[::2], out[1::2]))
