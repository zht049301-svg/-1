"""Capture normal and RPI diff-depth streams in the same public session."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from baq_hft.edl import JsonlSink, ParquetEventStore
from baq_hft.events import DiffDepth, parse_diff_depth
from baq_hft.feed import BookFeed
from baq_hft.mdg import collect
from baq_hft.replay import book_digest
from baq_hft.snapshot import fetch_depth_snapshot, fetch_rpi_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--out", default="data/capture_dual_book")
    args = parser.parse_args(argv)
    symbol = args.symbol.upper()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    normal_feed = BookFeed(
        symbol,
        lambda: fetch_depth_snapshot(symbol, limit=args.limit),
        allow_resync=False,
    )
    rpi_feed = BookFeed(
        symbol,
        lambda: fetch_rpi_depth_snapshot(symbol),
        allow_resync=False,
    )
    normal: list[DiffDepth] = []
    rpi: list[DiffDepth] = []
    raw = JsonlSink(out / "raw_events.jsonl", fsync_every=1)
    started = time.time_ns()

    def sink(event) -> None:
        raw.write(json.loads(event.to_json()))
        payload = event.payload.get("data", {})
        if not {"U", "u", "pu"}.issubset(payload):
            return
        is_rpi = "@rpiDepth" in event.stream_type
        diff = parse_diff_depth(
            payload,
            is_rpi=is_rpi,
            recv_wall_ns=event.recv_wall_ns,
            recv_mono_ns=event.recv_mono_ns,
            connection_id=event.connection_id,
            stream_type=event.stream_type,
        )
        if is_rpi:
            rpi.append(diff)
            rpi_feed.on_diff(diff)
        else:
            normal.append(diff)
            normal_feed.on_diff(diff)

    async def capture():
        task = asyncio.create_task(
            collect(
                [f"{symbol.lower()}@depth@100ms", f"{symbol.lower()}@rpiDepth@500ms"],
                sink,
                args.seconds,
            )
        )
        await asyncio.sleep(1.0)
        normal_snapshot, rpi_snapshot = await asyncio.gather(
            asyncio.to_thread(fetch_depth_snapshot, symbol, limit=args.limit),
            asyncio.to_thread(fetch_rpi_depth_snapshot, symbol),
        )
        for name, snapshot in (
            ("snapshot.json", normal_snapshot),
            ("rpi_snapshot.json", rpi_snapshot),
        ):
            (out / name).write_text(
                json.dumps(
                    {
                        "lastUpdateId": snapshot[0],
                        "bids": [[str(p), str(q)] for p, q in snapshot[1]],
                        "asks": [[str(p), str(q)] for p, q in snapshot[2]],
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        await asyncio.to_thread(normal_feed.start, normal_snapshot)
        await asyncio.to_thread(rpi_feed.start, rpi_snapshot)
        await task
        return normal_snapshot, rpi_snapshot

    normal_snapshot, rpi_snapshot = asyncio.run(capture())
    normal_store = ParquetEventStore(out / "events")
    rpi_store = ParquetEventStore(out / "rpi_events")
    normal_store.write_diffs(normal)
    rpi_store.write_diffs(rpi)
    normal_manifest = normal_store.manifest()
    rpi_manifest = rpi_store.manifest()
    raw_manifest = raw.manifest()
    raw.close()
    payload = {
        "symbol": symbol,
        "seconds": args.seconds,
        "started_wall_ns": started,
        "ended_wall_ns": time.time_ns(),
        "normal_diff_events": len(normal),
        "rpi_diff_events": len(rpi),
        "normal_state": normal_feed.book.state.value,
        "rpi_state": rpi_feed.book.state.value,
        "normal_digest": book_digest(normal_feed.book),
        "rpi_digest": book_digest(rpi_feed.book),
        "normal_last_update_id": normal_feed.book.last_update_id,
        "rpi_last_update_id": rpi_feed.book.last_update_id,
        "normal_snapshot": normal_snapshot[0],
        "rpi_snapshot": rpi_snapshot[0],
        "normal_manifest_files": normal_manifest["count"],
        "rpi_manifest_files": rpi_manifest["count"],
        "raw_lines": raw_manifest["lines"],
    }
    (out / "capture_meta.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
