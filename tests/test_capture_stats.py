"""Observed capture throughput tests."""

from __future__ import annotations

import json

from baq_hft.capture_stats import compute_capture_stats


def test_capture_stats_counts_connections(tmp_path) -> None:
    (tmp_path / "capture_meta.json").write_text(
        json.dumps({"started_wall_ns": 0, "ended_wall_ns": 2_000_000_000}),
        encoding="utf-8",
    )
    records = [
        {"connection_id": "public", "stream_type": "btcusdt@depth"},
        {"connection_id": "public", "stream_type": "btcusdt@depth"},
        {"connection_id": "market", "stream_type": "btcusdt@aggTrade"},
    ]
    (tmp_path / "raw_events.jsonl").write_text(
        "\n".join(json.dumps(record) for record in records) + "\n",
        encoding="utf-8",
    )
    result = compute_capture_stats(tmp_path)
    assert result["connections"]["public"]["messages"] == 2
    assert result["connections"]["market"]["messages"] == 1
    assert result["total_messages_per_second"] == 1.5
