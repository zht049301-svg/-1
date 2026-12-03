"""Leverage sensitivity arithmetic tests."""

from __future__ import annotations

from baq_hft.leverage import LeverageCase


def test_ten_x_full_notional_cost_is_two_percent_of_equity() -> None:
    case = LeverageCase(
        equity_u=50,
        leverage=10,
        notional_u=500,
        roundtrip_cost_bps=20,
        sigma_h_bps=2.5,
    )
    assert case.roundtrip_cost_u == 1.0
    assert case.cost_pct_equity == 0.02
    assert case.liquidation_buffer_pct == 0.096
    assert case.cost_to_sigma == 8.0
