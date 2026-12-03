"""Capture a snapshot + diff segment, store it, replay and compare."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth, parse_diff_depth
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
    args = parser.parse_args(argv)

    symbol = args.symbol.upper()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    feed = BookFeed(
        symbol,
        lambda: fetch_depth_snapshot(symbol, limit=args.limit),
        allow_resync=False,
    )
    collected: list[DiffDepth] = []

    def sink(event) -> None:
        payload = event.payload.get("data", {})
        if "U" in payload and "u" in payload and "pu" in payload:
            diff = parse_diff_depth(payload)
            collected.append(diff)
            feed.on_diff(diff)

    async def capture():
        task = asyncio.create_task(
            collect([f"{symbol.lower()}@depth@100ms"], sink, args.seconds)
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
    manifest = store.manifest()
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
                "live_state": feed.book.state.value,
                "live_last_update_id": feed.book.last_update_id,
                "replay_state": replay_state,
                "replay_last_update_id": replay_last,
                "digest": book_digest(feed.book),
                "match": match,
                "manifest": manifest["count"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
