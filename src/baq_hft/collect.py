"""Collect public Binance USD-M WebSocket messages to JSONL (no keys)."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from baq_hft.mdg import collect

DEFAULT_STREAMS = (
    "btcusdt@depth@100ms",
    "btcusdt@bookTicker",
    "btcusdt@aggTrade",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--streams", nargs="+", default=list(DEFAULT_STREAMS))
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--out", default="data/raw.jsonl")
    args = parser.parse_args(argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    handle = out.open("a", encoding="utf-8")
    count = 0

    def sink(event) -> None:
        nonlocal count
        handle.write(event.to_json() + "\n")
        count += 1

    try:
        asyncio.run(collect(args.streams, sink, args.seconds))
    finally:
        handle.close()
    print(
        json.dumps(
            {
                "streams": args.streams,
                "seconds": args.seconds,
                "messages": count,
                "out": str(out),
            },
            ensure_ascii=False,
        )
    )
    return 0 if count > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
