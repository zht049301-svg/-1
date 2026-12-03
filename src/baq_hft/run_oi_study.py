"""Run an exploratory OI/taker-flow IC study."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from statistics import NormalDist

from baq_hft.market_rest import (
    fetch_kline_rows,
    fetch_open_interest_hist,
    fetch_taker_long_short_ratio,
)
from baq_hft.oi_flow import build_points, summarize_points


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--out", default="reports/oi_flow_30d.json")
    args = parser.parse_args(argv)
    requested_days = args.days
    days = min(requested_days, 29)
    end = int(time.time() * 1000)
    start = end - days * 86_400_000
    results = []
    for symbol in args.symbols:
        try:
            oi = fetch_open_interest_hist(symbol, start_ms=start, end_ms=end)
            taker = fetch_taker_long_short_ratio(symbol, start_ms=start, end_ms=end)
            klines = fetch_kline_rows(symbol, interval="1h", start_ms=start, end_ms=end)
            summary = summarize_points(
                build_points(oi_rows=oi, taker_rows=taker, kline_rows=klines)
            )
            if summary.get("samples", 0) >= 3:
                values = [
                    summary[key]
                    for key in ("oi_ic_1h", "oi_ic_4h", "taker_ic_1h", "taker_ic_4h")
                ]
                threshold = NormalDist().inv_cdf(1 - 0.05 / (2 * 12)) / math.sqrt(
                    summary["samples"]
                )
                summary["multiple_testing_threshold"] = threshold
                summary["max_abs_ic"] = max(abs(value) for value in values)
                summary["status"] = (
                    "NO_SIGNAL"
                    if summary["max_abs_ic"] < threshold
                    else "EXPLORATORY"
                )
            results.append({"symbol": symbol, **summary})
        except Exception as exc:
            results.append({"symbol": symbol, "error": str(exc)})
    payload = {
        "days": days,
        "requested_days": requested_days,
        "results": results,
        "status": "OBSERVATION_ONLY",
        "boundary": "public OI/taker/klines; no account, no order",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "symbols": len(results)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
