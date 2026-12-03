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
    feed.start()

    def sink(event) -> None:
        payload = event.payload.get("data", {})
        if "U" in payload and "u" in payload and "pu" in payload:
            feed.on_diff(parse_diff_depth(payload))

    asyncio.run(
        collect([f"{symbol.lower()}@depth@100ms"], sink, args.seconds)
    )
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
