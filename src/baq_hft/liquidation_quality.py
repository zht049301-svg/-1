"""Quality checks for a liquidation capture."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore, liquidation_events_dir


def evaluate_liquidation_capture(capture_dir: str | Path) -> dict:
    capture = Path(capture_dir)
    raw_path = capture / "raw_events.jsonl"
    manifest_path = capture / "raw_manifest.json"
    if not raw_path.exists() or not manifest_path.exists():
        raise FileNotFoundError("raw_events.jsonl and raw_manifest.json required")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_sha = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    orders = ParquetEventStore(liquidation_events_dir(capture)).read_liquidations(um_only=True)
    raw_lines = sum(
        1 for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()
    )
    issues = []
    if raw_sha != manifest.get("sha256"):
        issues.append("raw sha256 mismatch")
    if raw_lines < len(orders):
        issues.append(f"normalized UM exceeds raw: {raw_lines}/{len(orders)}")
    if any(order.side not in {"BUY", "SELL"} for order in orders):
        issues.append("unknown liquidation side")
    if orders != sorted(orders, key=lambda order: (order.E, order.trade_time, order.symbol)):
        issues.append("events not ordered by event/trade time")
    if not orders:
        issues.append("no liquidation events")
    return {
        "capture": str(capture),
        "raw_lines": raw_lines,
        "event_count": len(orders),
        "symbols": sorted({order.symbol for order in orders}),
        "status": "PASS" if not issues else "FAIL",
        "issues": issues,
        "limitation": "1s snapshot stream; not a complete per-fill liquidation ledger",
        "um_only": True,
        "cm_skipped": raw_lines - len(orders),
    }
