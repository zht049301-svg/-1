"""Run the no-trade Paper control on a captured snapshot + diff segment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.obr import OrderBook
from baq_hft.paper import NoTradePaper
from baq_hft.snapshot import parse_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_5s_b")
    parser.add_argument("--symbol", default="BTCUSDT")
    args = parser.parse_args(argv)

    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    diffs = ParquetEventStore(capture / "events").read_diffs(args.symbol)
    book = OrderBook(args.symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    paper = NoTradePaper(args.symbol)
    for diff in diffs:
        book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
        paper.on_book(book.view())
    print(json.dumps(paper.summary(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
