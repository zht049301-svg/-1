"""Compare normal and RPI books from a synchronized capture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.obr import BookState, OrderBook
from baq_hft.rpi_analysis import (
    compare_books,
    predictive_summary,
    summarize_comparisons,
)
from baq_hft.snapshot import parse_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_dual_book")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--out", default="reports/rpi_compare.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    normal_snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    rpi_snapshot = parse_depth_snapshot(
        json.loads((capture / "rpi_snapshot.json").read_text(encoding="utf-8"))
    )
    normal = OrderBook(args.symbol)
    rpi = OrderBook(args.symbol)
    normal.start_buffering()
    rpi.start_buffering()
    normal.apply_snapshot(*normal_snapshot)
    rpi.apply_snapshot(*rpi_snapshot)
    normal_diffs = ParquetEventStore(capture / "events").read_diffs(args.symbol)
    rpi_diffs = ParquetEventStore(capture / "rpi_events").read_diffs(args.symbol)
    rpi_index = 0
    last_rpi_event_ms = None
    comparisons = []
    errors = []
    for diff in normal_diffs:
        try:
            normal.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
            while rpi_index < len(rpi_diffs) and rpi_diffs[rpi_index].E <= diff.E:
                r = rpi_diffs[rpi_index]
                rpi.apply_diff(r.U, r.u, r.pu, list(r.bids), list(r.asks))
                last_rpi_event_ms = r.E
                rpi_index += 1
            if (
                normal.state is BookState.LIVE_VALID
                and rpi.state is BookState.LIVE_VALID
                and normal.bids
                and normal.asks
                and rpi.bids
                and rpi.asks
            ):
                age = (
                    float(diff.E - last_rpi_event_ms)
                    if last_rpi_event_ms is not None
                    else None
                )
                comparisons.append(
                    compare_books(diff.E, normal, rpi, rpi_age_ms=age)
                )
        except Exception as exc:
            errors.append({"E": diff.E, "error": str(exc)})
            break
    payload = {
        "capture": str(capture),
        "symbol": args.symbol,
        "summary": summarize_comparisons(comparisons),
        "predictive": predictive_summary(comparisons),
        "errors": errors,
        "boundary": "normal/RPI books separate; no order, no key",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "samples": len(comparisons)}))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
