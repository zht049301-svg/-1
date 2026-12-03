"""Streaming/direct parity tests."""

from __future__ import annotations

from baq_hft.events import DiffDepth
from baq_hft.run_parity import direct_path, streaming_path


def test_streaming_and_direct_match_on_same_event_order() -> None:
    snapshot = (100, [(99.0, 1.0)], [(101.0, 1.0)])
    diffs = [
        DiffDepth("BTCUSDT", 1, 95, 105, 90, ((99.0, 2.0),), ()),
        DiffDepth("BTCUSDT", 2, 106, 110, 105, (), ((101.0, 0.0),)),
    ]
    streaming = streaming_path(snapshot, diffs, "BTCUSDT")
    direct = direct_path(snapshot, diffs, "BTCUSDT")
    assert streaming["book_digest"] == direct["book_digest"]
    assert streaming["feature_digest"] == direct["feature_digest"]
