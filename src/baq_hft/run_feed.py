"""Live public diff-depth feed smoke (no keys, no orders)."""

from __future__ import annotations

import argparse
import asyncio
import json

from baq_hft.events import parse_diff_depth
from baq_hft.feed import BookFeed
from baq_hft.mdg import collect
from baq_hft.snapshot import fetch_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args(argv)

    symbol = args.symbol.upper()
    feed = BookFeed(
        symbol,
        lambda: fetch_depth_snapshot(symbol, limit=args.limit),
    )
    collected = []

    def sink(event) -> None:
        payload = event.payload.get("data", {})
        if "U" in payload and "u" in payload and "pu" in payload:
            diff = parse_diff_depth(payload)
            collected.append(diff)
            feed.on_diff(diff)

    async def run() -> None:
        task = asyncio.create_task(
            collect([f"{symbol.lower()}@depth@100ms"], sink, args.seconds)
        )
        # Buffer diffs first, then snapshot: official sync order.
        await asyncio.sleep(1.0)
        await asyncio.to_thread(feed.start)
        await task

    asyncio.run(run())
    view = feed.book.view()
    print(
        json.dumps(
            {
                "symbol": symbol,
                "validity": feed.validity.value,
                "state": view.state.value,
                "last_update_id": view.last_update_id,
                "best_bid": view.best_bid,
                "best_ask": view.best_ask,
                "messages": feed.stats.messages,
                "applied": feed.stats.applied,
                "gaps": feed.stats.gaps,
                "resyncs": feed.stats.resyncs,
            },
            ensure_ascii=False,
        )
    )
    return 0 if feed.validity.value == "VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main())
