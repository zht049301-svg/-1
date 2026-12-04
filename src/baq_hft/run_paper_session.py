"""Replay a stored capture through the offline paper runtime.

Read-only with respect to exchanges: no key, no account, no orders.  The
snapshot and diff events must already exist locally.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.obr import OrderBook
from baq_hft.paper_runtime import (
    NoTradeStrategy,
    OneTradeDemoStrategy,
    PaperEngine,
    PaperLedger,
    RiskLimits,
)
from baq_hft.snapshot import parse_depth_snapshot


def build_strategy(name: str, qty: float, hold_events: int):
    if name == "no-trade":
        return NoTradeStrategy()
    if name == "demo-one-trade":
        return OneTradeDemoStrategy(qty=qty, hold_events=hold_events)
    raise ValueError(f"unknown strategy: {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_60s")
    parser.add_argument("--events", default=None, help="override event store path")
    parser.add_argument("--snapshot", default=None, help="override snapshot path")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--strategy", default="no-trade")
    parser.add_argument("--qty", type=float, default=0.002)
    parser.add_argument("--hold-events", type=int, default=50)
    parser.add_argument("--db", default="state/paper_runtime.sqlite3")
    parser.add_argument("--session", default=None)
    parser.add_argument("--max-events", type=int, default=None)
    parser.add_argument("--mark-every", type=int, default=200)
    parser.add_argument("--kill-switch", default="state/HALT")
    parser.add_argument("--reconcile-only", action="store_true")
    args = parser.parse_args(argv)

    session_id = args.session or f"{args.symbol}-{args.strategy}"
    ledger = PaperLedger(args.db)
    if args.reconcile_only:
        print(json.dumps(ledger.reconcile(session_id), indent=2, ensure_ascii=False))
        return 0

    capture = Path(args.capture)
    events_path = Path(args.events) if args.events else capture / "events"
    snapshot_path = Path(args.snapshot) if args.snapshot else capture / "snapshot.json"
    snapshot = parse_depth_snapshot(
        json.loads(snapshot_path.read_text(encoding="utf-8"))
    )
    store = ParquetEventStore(events_path)
    diffs = store.read_diffs(args.symbol)
    book = OrderBook(args.symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    limits = RiskLimits()
    engine = PaperEngine(
        session_id=session_id,
        symbol=args.symbol,
        book=book,
        strategy=build_strategy(args.strategy, args.qty, args.hold_events),
        ledger=ledger,
        limits=limits,
        kill_switch=Path(args.kill_switch),
        mark_every=args.mark_every,
    )
    state = engine.start_or_resume()
    summary = engine.run(diffs, max_events=args.max_events)
    summary["resume_state"] = state
    summary["reconciliation"] = ledger.reconcile(session_id)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["reconciliation"]["equity_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
