"""G0 report tests with an explicitly controlled fault-injection artifact."""

from __future__ import annotations

import json

from baq_hft.edl import JsonlSink, ParquetEventStore
from baq_hft.events import DiffDepth
from baq_hft.quality import evaluate_capture


def make_capture(tmp_path, *, gap: bool = False):
    snapshot = {
        "lastUpdateId": 100,
        "bids": [["99", "1"]],
        "asks": [["101", "1"], ["103", "1"]],
    }
    (tmp_path / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")
    diffs = [
        DiffDepth(
            "BTCUSDT", 1000, 95, 105, 90, ((99.0, 2.0),), (),
            recv_wall_ns=1000 * 1_000_000 + 20_000_000,
            recv_mono_ns=1,
        ),
        DiffDepth(
            "BTCUSDT", 2000, 106, 110, 105 if not gap else 104,
            (), ((101.0, 0.0),),
            recv_wall_ns=2000 * 1_000_000 + 20_000_000,
            recv_mono_ns=2,
        ),
        DiffDepth(
            "BTCUSDT", 3000, 111, 120, 110, ((98.0, 3.0),), (),
            recv_wall_ns=3000 * 1_000_000 + 20_000_000,
            recv_mono_ns=3,
        ),
    ]
    store = ParquetEventStore(tmp_path / "events")
    store.write_diffs(diffs)
    store.manifest()
    raw = JsonlSink(tmp_path / "raw_events.jsonl")
    for _ in range(3):
        raw.write(
            {
                "connection_id": "public",
                "stream_type": "btcusdt@depth@100ms",
                "payload": {"data": {}},
            }
        )
    raw.close()
    raw.manifest()
    (tmp_path / "g0_resync_evidence.json").write_text(
        json.dumps({"reconnect_success": True, "resync_success": True}),
        encoding="utf-8",
    )
    return tmp_path / "raw_events.jsonl"


def test_g0_all_pass_with_controlled_evidence(tmp_path) -> None:
    raw = make_capture(tmp_path)
    result = evaluate_capture(tmp_path, raw_path=raw)
    assert result["overall"] == "PASS"
    assert {gate["gate"]: gate["status"] for gate in result["gates"]} == {
        "G0-A": "PASS",
        "G0-B": "PASS",
        "G0-C": "PASS",
        "G0-D": "PASS",
        "G0-E": "PASS",
        "G0-F": "PASS",
    }


def test_g0_gap_is_not_silently_accepted(tmp_path) -> None:
    raw = make_capture(tmp_path, gap=True)
    result = evaluate_capture(tmp_path, raw_path=raw)
    assert result["overall"] == "FAIL"
    gate_b = next(gate for gate in result["gates"] if gate["gate"] == "G0-B")
    assert gate_b["status"] == "FAIL"
