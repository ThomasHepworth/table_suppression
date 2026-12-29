#define R_NO_REMAP
#include <R.h>
#include <Rinternals.h>
#include <R_ext/Rdynload.h>
#include <R_ext/Visibility.h>
#include <stdint.h>

extern void ts_v1(const int32_t *config, const int32_t *data,
                  int32_t *out, int32_t *status);

/* Check the buffer lengths here, even for direct calls from R. Rust
   validates all policy fields, dimensions and counts before using them. */
static SEXP ts_mask(SEXP config, SEXP data) {
    if (TYPEOF(config) != INTSXP || XLENGTH(config) != 8 ||
        TYPEOF(data) != INTSXP || XLENGTH(data) != INTEGER(config)[0] ||
        XLENGTH(data) < 1 || XLENGTH(data) > 1000000)
        Rf_error("Invalid suppression buffers");

    SEXP mask = PROTECT(Rf_allocVector(LGLSXP, XLENGTH(data)));
    int32_t status = -1;
    ts_v1(INTEGER(config), INTEGER(data), LOGICAL(mask), &status);
    UNPROTECT(1);
    /* A failed call never exposes the uninitialised mask. */
    return status ? Rf_ScalarInteger(status) : mask;
}

static const R_CallMethodDef calls[] = {
    {"ts_mask", (DL_FUNC) &ts_mask, 2},
    {NULL, NULL, 0}
};

void attribute_visible R_init_tablesuppress(DllInfo *dll) {
    R_registerRoutines(dll, NULL, calls, NULL, NULL);
    R_useDynamicSymbols(dll, FALSE);
    R_forceSymbols(dll, TRUE);
}
