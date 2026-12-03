"""Taker simulation and stress tests."""

from __future__ import annotations

from baq_hft.sim import stress_taker, taker_trade


def test_long_and_short_direction() -> None:
    long = taker_trade(
        "LONG", entry_bid=100, entry_ask=101, exit_bid=103, exit_ask=104, slippage_bps=0
    )
    short = taker_trade(
        "SHORT", entry_bid=100, entry_ask=101, exit_bid=97, exit_ask=98, slippage_bps=0
    )
    assert long.gross_bps > 0
    assert short.gross_bps > 0
    assert long.net_bps < long.gross_bps


def test_slippage_stress_monotonic() -> None:
    results = stress_taker(
        "LONG", entry_bid=100, entry_ask=101, exit_bid=104, exit_ask=105
    )
    nets = [result.net_bps for result in results]
    assert nets == sorted(nets, reverse=True)
