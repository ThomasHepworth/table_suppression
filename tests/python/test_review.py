from dataclasses import FrozenInstanceError

import pytest
from table_suppress import (
    NoVerifiedResult,
    PrimaryOnlyWarning,
    SuppressionPolicy,
    TableSuppression,
    UnsafeTable,
)

DATA = [[5, 1, 25], [2, 9, 4], [1, 5, 3]]


def test_policy_overrides_and_private_decisions():
    p = SuppressionPolicy(add_totals="both", placeholder="~")
    t = TableSuppression(DATA, policy=p)
    with pytest.raises(FrozenInstanceError):
        p.threshold = 4
    with pytest.raises(NoVerifiedResult):
        t.explain()
    public = t.suppress()
    report = t.explain()
    assert report["primary_cells"] == report["additional_cells"] == 3
    assert report["hidden_cells"] == 6 and report["hidden_sum"] == 23
    report["policy"]["threshold"] = 17
    assert t.policy["threshold"] == p.threshold == 2
    assert t.audit(public)["status"] == "verified"
    assert TableSuppression(DATA, policy=p, placeholder=None).suppress()[0][0] is None
    with pytest.warns(PrimaryOnlyWarning):
        t.suppress(suppression="primary")
    with pytest.raises(NoVerifiedResult):
        t.explain()
    with pytest.raises(ValueError):
        SuppressionPolicy(min_values=1)
    with pytest.raises(TypeError):
        TableSuppression(DATA, policy={})


def test_audit_distinguishes_arithmetic_from_selection_and_keeps_last_result():
    t = TableSuppression([[1, 7, 7]], known_totals="row")
    result = t.suppress()
    assert t.audit(result)["status"] == "verified"
    alternative = t.audit([[None, 7, None]])
    assert alternative["status"] == "arithmetic_only"
    assert alternative["cells"] == [
        dict(row=1, column=j, minimum=0, maximum=8) for j in (1, 3)
    ]
    assert t.audit([[None, 7, 7]]) == dict(
        status="unsafe", cells=[dict(row=1, column=1, minimum=1, maximum=1)], exposed=[]
    )
    assert t.audit([[1, 7, 7]])["exposed"] == [(1, 1)]
    with pytest.raises(ValueError):
        t.audit([[None, 7, 6]])
    assert t.suppressed == result


def test_audit_totals_and_invalid_masks():
    t = TableSuppression(DATA, add_totals="both", placeholder="[c]")
    p = t.suppress()
    for bad in ("[c]", "20"):
        p[-1][-1] = bad
        with pytest.raises(ValueError):
            t.audit(p)
    with pytest.raises(ValueError):
        t.audit([[None]])
    tiny = TableSuppression([[1, 1]], known_totals="none", add_totals="row")
    assert tiny.audit([[None, None, 2]])["exposed"] == [(1, 3)]
    with pytest.raises(UnsafeTable):
        tiny.suppress()
    with pytest.raises(NoVerifiedResult):
        tiny.explain()


def test_joint_bounds_are_tighter_than_individual_rows():
    t = TableSuppression([[1, 7], [5, 2]])
    result = t.audit([[None] * 2 for _ in range(2)])
    assert [(c["minimum"], c["maximum"]) for c in result["cells"]] == [
        (0, 6), (2, 8), (0, 6), (1, 7)]
    assert result["status"] == "verified"
    t = TableSuppression([[1, 1]], known_totals="row", min_values=4)
    assert t.audit([[None, None]])["status"] == "unsafe"


def test_no_equations_and_int32_limit():
    t = TableSuppression([[2]], known_totals="none")
    assert t.audit([[None]])["cells"][0]["maximum"] == 2**31 - 1
    t = TableSuppression([[2**31 - 1, 8]], known_totals="row")
    assert t.audit([[None, None]])["cells"][0]["minimum"] == 8


def test_walkthrough_is_local_and_uses_only_the_verified_mask():
    import json
    import re

    t = TableSuppression(DATA)
    with pytest.raises(NoVerifiedResult):
        t.walkthrough()
    t.suppress(placeholder="</script><img>", add_totals="both")
    page = t.walkthrough()
    assert "PRIVATE REVIEW" in page and "<img>" not in page and "https://" not in page
    data = json.loads(re.search(r"const d=(.*), rows=d.counts", page)[1])
    assert data["counts"] == DATA
    assert sum(data["primary"]) == 3
    assert data["gaps"] == [True, True, False] * 3
    assert data["add"] == "both"
