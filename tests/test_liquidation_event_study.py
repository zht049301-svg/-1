"""Observational liquidation event-study tests."""

from __future__ import annotations

from baq_hft.liquidation_event_study import event_return, summarize_event_returns


def rows() -> list[tuple[int, float, float, float, float, float, int]]:
    return [
        (index * 60_000, 100 + index, 101 + index, 99 + index, 100 + index, 1, index * 60_000 + 59_999)
        for index in range(25)
    ]


def test_event_return_horizons() -> None:
    result = event_return(
        window_start_ms=10 * 60_000,
        symbol="BTCUSDT",
        side="SELL",
        rows=rows(),
    )
    assert result.entry_close == 109
    assert result.post_1m_bps is not None
    assert result.post_1m_bps > 0
    assert result.post_5m_bps is not None


def test_empty_summary_is_observation_only() -> None:
    assert summarize_event_returns([])["status"] == "OBSERVATION_ONLY"
