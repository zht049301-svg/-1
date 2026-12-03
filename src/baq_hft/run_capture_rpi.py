"""Capture the official public RPI diff-depth stream and its REST snapshot."""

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
from baq_hft.obr import SequenceGap
from baq_hft.replay import book_digest, replay
from baq_hft.snapshot import fetch_rpi_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--out", default="data/capture_rpi")
    args = parser.parse_args(argv)

    symbol = args.symbol.upper()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stream = f"{symbol.lower()}@rpiDepth@500ms"
    feed = BookFeed(
        symbol,
        lambda: fetch_rpi_depth_snapshot(symbol),
        allow_resync=False,
    )
    diffs: list[DiffDepth] = []
    raw_sink = JsonlSink(out / "raw_events.jsonl", fsync_every=1)
    started_ns = time.time_ns()

    def sink(event) -> None:
        raw_sink.write(json.loads(event.to_json()))
        payload = event.payload.get("data", {})
        if not {"U", "u", "pu"}.issubset(payload):
            return
        diff = parse_diff_depth(
            payload,
            is_rpi=True,
            recv_wall_ns=event.recv_wall_ns,
            recv_mono_ns=event.recv_mono_ns,
            connection_id=event.connection_id,
            stream_type=event.stream_type,
        )
        diffs.append(diff)
        feed.on_diff(diff)

    async def capture():
        task = asyncio.create_task(collect([stream], sink, args.seconds))
        await asyncio.sleep(1.0)
        snapshot = await asyncio.to_thread(fetch_rpi_depth_snapshot, symbol)
        (out / "snapshot.json").write_text(
            json.dumps(
                {
                    "lastUpdateId": snapshot[0],
                    "bids": [[str(price), str(qty)] for price, qty in snapshot[1]],
                    "asks": [[str(price), str(qty)] for price, qty in snapshot[2]],
                    "source": "GET /fapi/v1/rpiDepth",
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        await asyncio.to_thread(feed.start, snapshot)
        await task
        return snapshot

    snapshot = asyncio.run(capture())
    store = ParquetEventStore(out / "events")
    store.write_diffs(diffs)
    store.manifest()
    raw_manifest = raw_sink.manifest()
    raw_sink.close()
    (out / "capture_meta.json").write_text(
        json.dumps(
            {
                "symbol": symbol,
                "stream": stream,
                "source": "official public @rpiDepth@500ms",
                "seconds": args.seconds,
                "started_wall_ns": started_ns,
                "ended_wall_ns": time.time_ns(),
                "diff_events": len(diffs),
                "snapshot_last_update_id": snapshot[0],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        replayed = replay(snapshot, diffs, symbol=symbol)
        replay_state = replayed.state.value
        replay_last = replayed.last_update_id
        replay_digest = book_digest(replayed)
    except SequenceGap:
        replay_state = "GAP"
        replay_last = None
        replay_digest = None
    match = (
        replay_state == "LIVE_VALID"
        and feed.book.state.value == "LIVE_VALID"
        and feed.book.last_update_id == replay_last
        and book_digest(feed.book) == replay_digest
    )
    print(
        json.dumps(
            {
                "symbol": symbol,
                "diff_events": len(diffs),
                "live_state": feed.book.state.value,
                "live_last_update_id": feed.book.last_update_id,
                "replay_state": replay_state,
                "replay_last_update_id": replay_last,
                "match": match,
                "raw_lines": raw_manifest["lines"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
