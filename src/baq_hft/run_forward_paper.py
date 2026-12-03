"""Run the P8 local forward Paper harness on a captured book and trades."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.features import FeatureEngine
from baq_hft.obr import BookInvariantError, OrderBook, SequenceGap
from baq_hft.paper import ForwardFeaturePaper
from baq_hft.snapshot import parse_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_g0")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--out", default="reports/forward_paper.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    store = ParquetEventStore(capture / "events")
    diffs = store.read_diffs(args.symbol)
    trades = store.read_trades(args.symbol)
    book = OrderBook(args.symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    engine = FeatureEngine()
    paper = ForwardFeaturePaper(args.symbol, approved_strategy=False)
    trade_cursor = 0
    errors = []
    for diff in diffs:
        try:
            book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
            if book.state.value != "LIVE_VALID":
                continue
            batch = []
            while trade_cursor < len(trades) and trades[trade_cursor].T <= diff.E:
                trade = trades[trade_cursor]
                batch.append((trade.q, trade.nq if trade.nq is not None else trade.q, trade.m))
                trade_cursor += 1
            feature = engine.update(book, diff.E * 1_000_000, trades=batch)
            paper.on_feature(feature)
        except (SequenceGap, BookInvariantError, ValueError) as exc:
            errors.append({"E": diff.E, "error": str(exc)})
            break
    summary = paper.summary()
    summary.update(
        {
            "capture": str(capture),
            "diff_events": len(diffs),
            "trade_events": len(trades),
            "errors": errors,
            "boundary": "no account, no key, no Testnet, no order, no fill",
        }
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "events": summary["events"], "trades": 0}))
    return 0 if summary["events"] > 0 and not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
