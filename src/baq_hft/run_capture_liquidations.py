"""Capture Binance public all-market liquidation snapshots."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from baq_hft.edl import JsonlSink, ParquetEventStore
from baq_hft.events import parse_liquidation
from baq_hft.mdg import CollectorStats, collect


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--out", default="data/liquidations")
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = JsonlSink(out / "raw_events.jsonl", fsync_every=1)
    orders = []
    cm_skipped = 0
    stats = CollectorStats()
    started = time.time_ns()

    def sink(event) -> None:
        nonlocal cm_skipped
        raw.write(json.loads(event.to_json()))
        try:
            order = parse_liquidation(
                event.payload,
                recv_wall_ns=event.recv_wall_ns,
                recv_mono_ns=event.recv_mono_ns,
                connection_id=event.connection_id,
                stream_type=event.stream_type,
            )
        except ValueError:
            return
        if order.st != 1:
            cm_skipped += 1
            return
        orders.append(order)

    asyncio.run(
        collect(
            ["!forceOrder@arr"],
            sink,
            args.seconds,
            stats=stats,
        )
    )
    store = ParquetEventStore(out / "events")
    store.write_liquidations(orders)
    manifest = store.manifest()
    raw_manifest = raw.manifest()
    raw.close()
    payload = {
        "source": "wss://fstream.binance.com/market/stream?streams=!forceOrder@arr",
        "started_wall_ns": started,
        "ended_wall_ns": time.time_ns(),
        "seconds": args.seconds,
        "liquidation_events": len(orders),
        "cm_skipped": cm_skipped,
        "collector": stats.to_dict(),
        "raw_lines": raw_manifest["lines"],
        "manifest_files": manifest["count"],
    }
    (out / "capture_meta.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
