"""Compute observed public/market WebSocket throughput from a capture."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def compute_capture_stats(capture_dir: str | Path) -> dict:
    capture = Path(capture_dir)
    meta_path = capture / "capture_meta.json"
    raw_path = capture / "raw_events.jsonl"
    if not meta_path.exists() or not raw_path.exists():
        raise FileNotFoundError("capture_meta.json and raw_events.jsonl are required")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    started = int(meta["started_wall_ns"])
    ended = int(meta["ended_wall_ns"])
    duration = max((ended - started) / 1_000_000_000, 1e-9)
    connection_counts: Counter[str] = Counter()
    stream_counts: defaultdict[str, Counter[str]] = defaultdict(Counter)
    lines = 0
    for line in raw_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        lines += 1
        connection = str(record.get("connection_id", "UNKNOWN"))
        stream = str(record.get("stream_type", "UNKNOWN"))
        connection_counts[connection] += 1
        stream_counts[connection][stream] += 1
    return {
        "capture": str(capture),
        "source": "OBSERVED_CAPTURE",
        "duration_seconds": round(duration, 6),
        "raw_lines": lines,
        "raw_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
        "connections": {
            connection: {
                "messages": count,
                "messages_per_second": round(count / duration, 3),
                "streams": dict(sorted(stream_counts[connection].items())),
            }
            for connection, count in sorted(connection_counts.items())
        },
        "total_messages": lines,
        "total_messages_per_second": round(lines / duration, 3),
        "note": "observed one 60s public capture; not a machine or network benchmark",
    }
