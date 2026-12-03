"""Funding calendar tests."""

from __future__ import annotations

from baq_hft.funding import FundingEvent, funding_cost_bps, funding_pnl_quote


def test_long_pays_positive_funding() -> None:
    events = [FundingEvent(8 * 3_600_000, 0.0001)]
    pnl = funding_pnl_quote(
        "LONG",
        notional=100.0,
        entry_ms=0,
        exit_ms=8 * 3_600_000,
        events=events,
    )
    assert pnl == -0.01
    assert funding_cost_bps(
        "LONG",
        notional=100.0,
        entry_ms=0,
        exit_ms=8 * 3_600_000,
        events=events,
    ) == 1.0


def test_short_receives_positive_funding_and_boundaries() -> None:
    events = [
        FundingEvent(8 * 3_600_000, 0.0001),
        FundingEvent(16 * 3_600_000, 0.0002),
    ]
    pnl = funding_pnl_quote(
        "SHORT",
        notional=100.0,
        entry_ms=8 * 3_600_000,
        exit_ms=16 * 3_600_000,
        events=events,
    )
    assert abs(pnl - 0.02) < 1e-12
