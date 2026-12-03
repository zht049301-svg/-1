"""Run a single-path E3 maker probe on a stored capture.

This is explicitly an evidence probe, not a promotion test.  L2 data cannot
recover queue position; the result is always labelled INSUFFICIENT_EVIDENCE.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.events import AggTrade
from baq_hft.execution import BookSnapshot, maker_round_trip, quote_at_latency
from baq_hft.obr import OrderBook
from baq_hft.snapshot import parse_depth_snapshot


def build_quotes(snapshot, diffs, symbol: str) -> list[BookSnapshot]:
    book = OrderBook(symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    quotes = []
    for diff in diffs:
        book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
        if book.state.value == "LIVE_VALID" and book.bids and book.asks:
            bids, asks = book.depth(5)
            quotes.append(
                BookSnapshot.from_levels(
                    diff.E * 1_000_000, bids, asks, source="capture_diff"
                )
            )
    return quotes


def volume_between(
    trades: list[AggTrade],
    *,
    start_ms: int,
    end_ms: int,
    buy_aggressor: bool,
    price_bound: float,
    upper: bool,
) -> float:
    total = 0.0
    for trade in trades:
        if not (start_ms <= trade.T <= end_ms):
            continue
        if bool(trade.m) == buy_aggressor:
            continue
        if (trade.p >= price_bound) if upper else (trade.p <= price_bound):
            total += trade.q
    return total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_60s")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--qty", type=float, default=0.001)
    parser.add_argument("--horizon-seconds", type=float, default=5.0)
    parser.add_argument("--out", default="reports/maker_study_60s.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    store = ParquetEventStore(capture / "events")
    diffs = store.read_diffs(args.symbol)
    trades = store.read_trades(args.symbol)
    quotes = build_quotes(snapshot, diffs, args.symbol)
    if len(quotes) < 2:
        raise SystemExit("not enough quote points")
    horizon_ms = int(args.horizon_seconds * 1000)
    executions = []
    for index, quote in enumerate(quotes[:-1]):
        exit_quote = quote_at_latency(
            quotes[index + 1 :],
            quote.timestamp_ns + horizon_ms * 1_000_000,
            0,
        )
        if exit_quote is None:
            continue
        entry_bid = quote.bids[0]
        exit_ask = exit_quote.asks[0]
        sell_volume = volume_between(
            trades,
            start_ms=quote.timestamp_ns // 1_000_000,
            end_ms=exit_quote.timestamp_ns // 1_000_000,
            buy_aggressor=False,
            price_bound=entry_bid.price,
            upper=False,
        )
        buy_volume = volume_between(
            trades,
            start_ms=quote.timestamp_ns // 1_000_000,
            end_ms=exit_quote.timestamp_ns // 1_000_000,
            buy_aggressor=True,
            price_bound=exit_ask.price,
            upper=True,
        )
        result = maker_round_trip(
            entry=quote,
            exit=exit_quote,
            qty=args.qty,
            entry_queue_ahead=entry_bid.qty,
            exit_queue_ahead=exit_ask.qty,
            entry_trade_volume=sell_volume,
            exit_trade_volume=buy_volume,
        )
        if result.entry.filled_qty > 0 and result.exit.filled_qty > 0:
            executions.append(result.to_dict())
    total_net = sum(item["net_pnl"] for item in executions)
    first_quote = quotes[0]
    last_quote = quotes[-1]
    path_bps = (
        (last_quote.bids[0].price - first_quote.asks[0].price)
        / first_quote.asks[0].price
        * 10_000
    )
    output = {
        "capture": str(capture),
        "symbol": args.symbol,
        "mode": "E3_MAKER_QUEUE_PROBE",
        "quote_points": len(quotes),
        "candidate_entries": len(quotes) - 1,
        "completed_round_trips": len(executions),
        "net_u": total_net,
        "path_buy_hold_bps": path_bps,
        "status": "INSUFFICIENT_EVIDENCE",
        "reason": "L2 cannot recover queue position; single 60s path",
        "interpretation": (
            "The completed probes are long-biased repeated entries on a rising "
            "single path; net_u is not alpha and cannot promote the strategy. "
            "The path_buy_hold_bps baseline makes the directional drift explicit."
        ),
        "results": executions,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "round_trips": len(executions), "status": output["status"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
