"""Cost precheck math tests."""

from __future__ import annotations

from baq_hft.cost_feasibility import cost_coverage, precheck, scale_sigma


def test_scale_sigma() -> None:
    assert round(scale_sigma(6.833, 5), 2) == 1.97
    assert round(scale_sigma(6.833, 60), 2) == 6.83


def test_cost_coverage() -> None:
    assert cost_coverage(2, 20) == 0.1
    assert cost_coverage(30, 20) == 1.5


def test_precheck_verdicts() -> None:
    rows = precheck(6.833, spread_bps=0.2, fee_bps=5, slippage_bps=5)
    assert [row.seconds for row in rows] == [5, 10, 30, 60]
    assert rows[0].verdict == "FAIL"
    assert rows[-1].coverage > rows[0].coverage
