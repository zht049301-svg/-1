"""Replay stored diff events from a snapshot and print the book digest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.replay import book_digest, replay
from baq_hft.snapshot import parse_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", default="data/events")
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--symbol", default="BTCUSDT")
    args = parser.parse_args(argv)

    snapshot = parse_depth_snapshot(
        json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    )
    store = ParquetEventStore(Path(args.events))
    diffs = store.read_diffs(args.symbol)
    book = replay(snapshot, diffs)
    print(
        json.dumps(
            {
                "symbol": args.symbol,
                "events": len(diffs),
                "state": book.state.value,
                "last_update_id": book.last_update_id,
                "digest": book_digest(book),
            },
            ensure_ascii=False,
        )
    )
    return 0 if book.state.value == "LIVE_VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main())
