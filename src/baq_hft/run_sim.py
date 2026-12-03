"""Run latency-aware E1 taker simulation on a stored quote timeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.execution import BookSnapshot, quote_at_latency, taker_round_trip
from baq_hft.obr import OrderBook
from baq_hft.snapshot import parse_depth_snapshot


def build_quote_timeline(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    diffs,
    symbol: str,
) -> list[BookSnapshot]:
    book = OrderBook(symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    quotes = []
    for diff in diffs:
        book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
        if book.state.value == "LIVE_VALID" and book.bids and book.asks:
            bids, asks = book.depth(10)
            quotes.append(
                BookSnapshot.from_levels(
                    diff.E * 1_000_000,
                    bids,
                    asks,
                    source="capture_diff",
                )
            )
    return quotes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_60s")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--side", default="LONG", choices=("LONG", "SHORT"))
    parser.add_argument("--qty", type=float, default=0.001)
    parser.add_argument("--horizon-seconds", type=float, default=5.0)
    parser.add_argument(
        "--latencies-ms",
        nargs="+",
        type=float,
        default=[50.0, 100.0, 250.0, 500.0],
    )
    parser.add_argument("--out", default="reports/execution_sim.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    diffs = ParquetEventStore(capture / "events").read_diffs(args.symbol)
    quotes = build_quote_timeline(snapshot, diffs, args.symbol)
    if len(quotes) < 2:
        raise SystemExit("not enough live quote points")
    signal_ns = quotes[0].timestamp_ns
    horizon_ns = int(args.horizon_seconds * 1_000_000_000)
    results = []
    for latency_ms in args.latencies_ms:
        entry = quote_at_latency(quotes, signal_ns, latency_ms)
        exit_quote = quote_at_latency(quotes, signal_ns + horizon_ns, latency_ms)
        if entry is None or exit_quote is None:
            results.append(
                {
                    "latency_ms": latency_ms,
                    "status": "NO_QUOTE",
                    "entry": entry is not None,
                    "exit": exit_quote is not None,
                }
            )
            continue
        trip = taker_round_trip(
            side=args.side,
            entry=entry,
            exit=exit_quote,
            qty=args.qty,
            latency_ms=latency_ms,
        )
        payload = trip.to_dict()
        payload["status"] = "SIMULATED"
        results.append(payload)
    output = {
        "capture": str(capture),
        "symbol": args.symbol,
        "side": args.side,
        "qty": args.qty,
        "horizon_seconds": args.horizon_seconds,
        "quote_points": len(quotes),
        "results": results,
        "interpretation": "single stored path; not a strategy edge or live fill",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "cases": len(results), "quotes": len(quotes)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
