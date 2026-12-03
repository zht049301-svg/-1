"""Parquet event store and deterministic replay tests."""

from __future__ import annotations

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth
from baq_hft.obr import BookState
from baq_hft.replay import book_digest, replay


def snapshot(last: int = 100):
    return last, [(99.0, 1.0)], [(101.0, 1.0)]


def diffs() -> list[DiffDepth]:
    return [
        DiffDepth("BTCUSDT", 1000, 95, 105, 90, ((99.0, 2.0),), ()),
        DiffDepth("BTCUSDT", 2000, 106, 110, 105, (), ((101.0, 0.0),)),
        DiffDepth("BTCUSDT", 3000, 111, 120, 110, ((98.0, 3.0),), ((102.0, 1.0),)),
    ]


def test_parquet_roundtrip(tmp_path) -> None:
    store = ParquetEventStore(tmp_path)
    paths = store.write_diffs(diffs())
    assert paths
    loaded = store.read_diffs("BTCUSDT")
    assert len(loaded) == 3
    assert loaded[0].U == 95
    manifest = store.manifest()
    assert manifest["count"] == 1


def test_replay_deterministic() -> None:
    one = replay(snapshot(), diffs())
    two = replay(snapshot(), diffs())
    assert one.state is BookState.LIVE_VALID
    assert one.last_update_id == 120
    assert book_digest(one) == book_digest(two)
    assert 101.0 not in one.asks
    assert one.bids[98.0] == 3.0
