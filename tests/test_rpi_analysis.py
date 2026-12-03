"""Normal/RPI comparison tests."""

from __future__ import annotations

from baq_hft.obr import OrderBook
from baq_hft.rpi_analysis import (
    compare_books,
    forward_mid_returns,
    predictive_summary,
    summarize_comparisons,
)


def book(bid: float, ask: float) -> OrderBook:
    value = OrderBook("BTCUSDT")
    value.start_buffering()
    value.apply_snapshot(1, [(bid, 1.0)], [(ask, 1.0)])
    value.state = value.state.LIVE_VALID
    return value


def test_rpi_comparison() -> None:
    comparison = compare_books(1, book(99, 101), book(99.2, 101.0), rpi_age_ms=400)
    assert comparison.mid_diff_bps > 0
    summary = summarize_comparisons([comparison])
    assert summary["samples"] == 1
    assert summary["status"] == "OBSERVATION_ONLY"
    assert summary["rpi_age_ms"]["median"] == 400


def test_forward_returns_and_predictive_summary() -> None:
    first = compare_books(0, book(99, 101), book(99.2, 101.0), rpi_age_ms=100)
    later = compare_books(1_000, book(100, 102), book(100.2, 102.0), rpi_age_ms=200)
    returns = forward_mid_returns([first, later], horizon_ms=1_000)
    assert returns == [ (101 / 100 - 1) * 10_000, None]
    assert predictive_summary([first, later])["status"] in {
        "OBSERVATION_ONLY",
        "EXPLORATORY_SIGNAL",
    }
