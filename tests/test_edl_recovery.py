"""Event-store crash-recovery tests."""

from __future__ import annotations

import pandas as pd

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth


def diff() -> DiffDepth:
    return DiffDepth("BTCUSDT", 1, 95, 105, 90, ((99.0, 2.0),), ())


def test_recover_promotes_valid_tmp_and_quarantines_corrupt(tmp_path) -> None:
    store = ParquetEventStore(tmp_path)
    store.write_diffs([diff()])
    temporary = tmp_path / "symbol=BTCUSDT" / "date=2026-12-05" / "diffs.parquet.tmp"
    temporary.parent.mkdir(parents=True)
    frame = pd.DataFrame([{"symbol": "BTCUSDT", "E": 2, "U": 106, "u": 110, "pu": 105}])
    frame.to_parquet(temporary, engine="fastparquet", index=False)
    corrupt = tmp_path / "corrupt.parquet.tmp"
    corrupt.write_bytes(b"not parquet")
    report = store.recover()
    assert report["promoted"]
    assert report["quarantined"]
    assert not corrupt.exists()
    assert (tmp_path / "quarantine").exists()
    assert report["manifest"]["count"] >= 1
