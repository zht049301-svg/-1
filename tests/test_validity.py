"""DataValidity five-state and feed freshness tests."""

from __future__ import annotations

from baq_hft.feed import BookFeed
from baq_hft.obr import BookState
from baq_hft.validity import DataValidity, ValidityMonitor


def test_validity_monitor_states() -> None:
    monitor = ValidityMonitor(degraded_after_ms=10, stale_after_ms=20)
    monitor.mark_event(1_000_000_000)
    assert monitor.sample(BookState.LIVE_VALID, 1_005_000_000).validity is DataValidity.VALID
    assert monitor.sample(BookState.LIVE_VALID, 1_015_000_000).validity is DataValidity.DEGRADED
    assert monitor.sample(BookState.LIVE_VALID, 1_030_000_000).validity is DataValidity.STALE
    assert monitor.sample(BookState.INVALID, 1_001_000_000).validity is DataValidity.INVALID
    assert monitor.sample(BookState.BUFFERING, 1_001_000_000).validity is DataValidity.RECOVERING


def test_feed_exposes_validity_sample() -> None:
    feed = BookFeed(
        "BTCUSDT",
        lambda: (100, [(99.0, 1.0)], [(101.0, 1.0)]),
    )
    feed.start()
    assert feed.validity_sample(0).validity is DataValidity.RECOVERING
