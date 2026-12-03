"""BookFeed synchronization tests (no network)."""

from __future__ import annotations

from baq_hft.events import DiffDepth
from baq_hft.feed import BookFeed
from baq_hft.obr import BookState
from baq_hft.snapshot import parse_depth_snapshot


def snapshot(last: int = 100):
    return last, [(99.0, 1.0)], [(101.0, 1.0)]


def diff(U: int, u: int, pu: int, bid_qty: float = 1.0) -> DiffDepth:
    return DiffDepth("BTCUSDT", 1, U, u, pu, ((99.0, bid_qty),), ())


def test_start_and_apply() -> None:
    feed = BookFeed("BTCUSDT", snapshot)
    feed.start()
    assert feed.book.state is BookState.SNAPSHOT_SYNC
    assert feed.on_diff(diff(95, 105, 90))
    assert feed.book.state is BookState.LIVE_VALID
    assert feed.on_diff(diff(106, 110, 105, 2.0))
    assert feed.book.view().best_bid_qty == 2.0


def test_gap_triggers_resync() -> None:
    feed = BookFeed("BTCUSDT", lambda: snapshot(200))
    feed.start(snapshot(100))
    feed.on_diff(diff(95, 105, 90))
    assert not feed.on_diff(diff(106, 110, 104))
    assert feed.stats.gaps == 1
    # resync snapshot is 200; buffered diff 106..110 is old -> invalid or dropped
    assert feed.book.last_update_id == 200


def test_parse_snapshot() -> None:
    last, bids, asks = parse_depth_snapshot(
        {"lastUpdateId": 7, "bids": [["1", "2"]], "asks": [["3", "4"]]}
    )
    assert last == 7
    assert bids == [(1.0, 2.0)]
    assert asks == [(3.0, 4.0)]
