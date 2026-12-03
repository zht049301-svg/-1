"""Run the E2 taker stress matrix on a stored capture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.execution import (
    DEFAULT_STRESS_CASES,
    AccountConstraints,
    BookSnapshot,
    run_stress,
)
from baq_hft.obr import OrderBook
from baq_hft.snapshot import parse_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_g0")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--side", default="LONG", choices=("LONG", "SHORT"))
    parser.add_argument("--qty", type=float, default=0.001)
    parser.add_argument("--out", default="reports/stress.json")
    args = parser.parse_args(argv)

    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    diffs = ParquetEventStore(capture / "events").read_diffs(args.symbol)
    book = OrderBook(args.symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    for diff in diffs:
        book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
    entry = BookSnapshot.from_levels(
        snapshot[0], snapshot[1], snapshot[2], source="capture_snapshot"
    )
    exit_book = BookSnapshot.from_levels(
        diffs[-1].E * 1_000_000,
        book.depth(5)[0],
        book.depth(5)[1],
        source="capture_last_valid_book",
    )
    results = run_stress(
        side=args.side,
        entry=entry,
        exit=exit_book,
        qty=args.qty,
        cases=DEFAULT_STRESS_CASES,
    )
    payload = {
        "capture": str(capture),
        "symbol": args.symbol,
        "side": args.side,
        "qty": args.qty,
        "entry_source": entry.source,
        "exit_source": exit_book.source,
        "results": results,
        "note": "ASSUMED stress inputs; not observed live execution",
        "interpretation": "single 60s price path; not a strategy signal or proof of edge",
    }
    constraints = AccountConstraints()
    entry_notional = args.qty * snapshot[2][0][0]
    payload["account_check"] = {
        "equity_u": constraints.equity_u,
        "leverage": constraints.leverage,
        "entry_notional_u": entry_notional,
        "check": constraints.check_notional(entry_notional).__dict__,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "cases": len(results)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
