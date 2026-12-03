"""Rebuild a liquidation Parquet capture from its raw JSONL archive."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.events import parse_liquidation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    raw = capture / "raw_events.jsonl"
    orders = []
    skipped = 0
    for line in raw.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        try:
            order = parse_liquidation(
                record.get("payload", record),
                recv_wall_ns=record.get("recv_wall_ns"),
                recv_mono_ns=record.get("recv_mono_ns"),
                connection_id=record.get("connection_id"),
                stream_type=record.get("stream_type"),
            )
        except ValueError:
            skipped += 1
            continue
        if order.st != 1:
            skipped += 1
            continue
        orders.append(order)
    out = Path(args.out) if args.out else capture / "events_um"
    store = ParquetEventStore(out)
    store.write_liquidations(orders)
    manifest = store.manifest()
    print(json.dumps({"um_events": len(orders), "skipped": skipped, "manifest": manifest["count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
