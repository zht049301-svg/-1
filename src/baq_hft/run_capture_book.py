"""Capture public raw events, snapshot + diff segment, store and replay."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from baq_hft.edl import JsonlSink, ParquetEventStore
from baq_hft.events import (
    AggTrade,
    DiffDepth,
    parse_agg_trade,
    parse_diff_depth,
)
from baq_hft.feed import BookFeed
from baq_hft.mdg import collect
from baq_hft.obr import SequenceGap
from baq_hft.replay import book_digest, replay
from baq_hft.snapshot import fetch_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--out", default="data/capture")
    parser.add_argument(
        "--streams",
        nargs="+",
        default=None,
        help="Optional explicit streams; defaults to depth + bookTicker + aggTrade",
    )
    args = parser.parse_args(argv)

    symbol = args.symbol.upper()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    streams = args.streams or [
        f"{symbol.lower()}@depth@100ms",
        f"{symbol.lower()}@bookTicker",
        f"{symbol.lower()}@aggTrade",
    ]
    feed = BookFeed(
        symbol,
        lambda: fetch_depth_snapshot(symbol, limit=args.limit),
        allow_resync=False,
    )
    collected: list[DiffDepth] = []
    trades: list[AggTrade] = []
    raw_sink = JsonlSink(out / "raw_events.jsonl", fsync_every=1)
    started_ns = time.time_ns()

    def sink(event) -> None:
        raw_sink.write(json.loads(event.to_json()))
        payload = event.payload.get("data", {})
        if "U" in payload and "u" in payload and "pu" in payload:
            is_rpi = "@rpiDepth" in event.stream_type
            diff = parse_diff_depth(
                payload,
                is_rpi=is_rpi,
                recv_wall_ns=event.recv_wall_ns,
                recv_mono_ns=event.recv_mono_ns,
                connection_id=event.connection_id,
                stream_type=event.stream_type,
            )
            collected.append(diff)
            feed.on_diff(diff)
        elif "a" in payload and "q" in payload and "nq" in payload:
            trades.append(
                parse_agg_trade(
                    payload,
                    recv_wall_ns=event.recv_wall_ns,
                    recv_mono_ns=event.recv_mono_ns,
                    connection_id=event.connection_id,
                    stream_type=event.stream_type,
                )
            )

    async def capture():
        task = asyncio.create_task(
            collect(streams, sink, args.seconds)
        )
        # Buffer diffs first, then snapshot (official sync order).
        await asyncio.sleep(1.0)
        snapshot = await asyncio.to_thread(
            fetch_depth_snapshot, symbol, limit=args.limit
        )
        snapshot_payload = {
            "lastUpdateId": snapshot[0],
            "bids": [[str(price), str(qty)] for price, qty in snapshot[1]],
            "asks": [[str(price), str(qty)] for price, qty in snapshot[2]],
        }
        (out / "snapshot.json").write_text(
            json.dumps(snapshot_payload, indent=2) + "\n",
            encoding="utf-8",
        )
        await asyncio.to_thread(feed.start, snapshot)
        await task
        return snapshot

    snapshot = asyncio.run(capture())

    store = ParquetEventStore(out / "events")
    store.write_diffs(collected)
    store.write_trades(trades)
    manifest = store.manifest()
    raw_manifest = raw_sink.manifest()
    raw_sink.close()
    (out / "capture_meta.json").write_text(
        json.dumps(
            {
                "symbol": symbol,
                "streams": streams,
                "seconds": args.seconds,
                "started_wall_ns": started_ns,
                "ended_wall_ns": time.time_ns(),
                "diff_events": len(collected),
                "trade_events": len(trades),
                "snapshot_last_update_id": snapshot[0],
                "schema_version": "hft-event-v2",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        replayed = replay(snapshot, store.read_diffs(symbol))
        replay_state = replayed.state.value
        replay_last = replayed.last_update_id
    except SequenceGap:
        replayed = None
        replay_state = "GAP"
        replay_last = None
    match = (
        replayed is not None
        and
        feed.book.last_update_id == replayed.last_update_id
        and book_digest(feed.book) == book_digest(replayed)
        and feed.validity.value == "VALID"
        and replayed.state.value == "LIVE_VALID"
    )
    print(
        json.dumps(
            {
                "symbol": symbol,
                "seconds": args.seconds,
                "messages": len(collected),
                "trades": len(trades),
                "live_state": feed.book.state.value,
                "live_last_update_id": feed.book.last_update_id,
                "replay_state": replay_state,
                "replay_last_update_id": replay_last,
                "digest": book_digest(feed.book),
                "match": match,
                "manifest": manifest["count"],
                "raw_lines": raw_manifest["lines"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
