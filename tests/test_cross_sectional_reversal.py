"""Cross-sectional reversal arithmetic tests."""

from __future__ import annotations

from baq_hft.cross_sectional_reversal import XSRevConfig, run_xsrev


def rows(symbol: str, slope: float):
    values = []
    for index in range(20):
        value = 100 + slope * index
        values.append((index * 86_400_000, value, value + 1, value - 1, value, 1, index))
    return values


def test_cross_sectional_selection_and_costs() -> None:
    result = run_xsrev(
        {"AAA": rows("AAA", 1), "BBB": rows("BBB", -1), "CCC": rows("CCC", 0)},
        config=XSRevConfig(lookback_days=7, hold_days=7, notional_per_leg=50),
    )
    assert result["metrics"]["trade_count"] > 0
    assert result["trades"][0]["long_symbol"] == "BBB"
    assert result["trades"][0]["short_symbol"] == "AAA"
    assert result["trades"][0]["fees_u"] == 0.1
