"""Zero-edge leverage sweep tests."""

from __future__ import annotations

from baq_hft.leverage_sweep import SweepCase


def test_zero_leverage_has_no_risk() -> None:
    result = SweepCase(
        leverage=0,
        trials=100,
        trades_per_trial=10,
        initial_equity=50,
        sigma_bps=8.5,
        cost_bps=20,
    ).run()
    assert result["median_terminal_u"] == 50
    assert result["ruin_probability"] == 0


def test_positive_leverage_is_not_a_free_edge() -> None:
    result = SweepCase(
        leverage=10,
        trials=100,
        trades_per_trial=50,
        initial_equity=50,
        sigma_bps=8.5,
        cost_bps=20,
    ).run()
    assert result["median_terminal_u"] < 50
    assert result["median_max_drawdown"] > 0
