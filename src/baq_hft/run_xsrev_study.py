"""Run fixed-universe XSREV-7D-V1 on public daily perp klines."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from baq_hft.cross_sectional_reversal import XSRevConfig, run_xsrev, split_xsrev, timestamp_ms
from baq_hft.market_rest import fetch_kline_rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"],
    )
    parser.add_argument("--years", type=int, default=6)
    parser.add_argument("--out", default="reports/xsrev_7d_v1.json")
    args = parser.parse_args(argv)
    end = int(time.time() * 1000)
    start = end - args.years * 365 * 86_400_000
    series = {}
    errors = []
    for symbol in args.symbols:
        try:
            series[symbol] = fetch_kline_rows(
                symbol,
                interval="1d",
                start_ms=start,
                end_ms=end,
            )
        except Exception as exc:
            errors.append({"symbol": symbol, "error": str(exc)})
    result = run_xsrev(series, config=XSRevConfig())
    result["periods"] = split_xsrev(
        result["trades"],
        capital_u=100,
        train_end_ms=timestamp_ms(2024),
        validation_end_ms=timestamp_ms(2026),
    )
    payload = {
        "experiment_id": "XSREV-7D-V1",
        "status": "OBSERVATION_ONLY",
        "years": args.years,
        "symbols": args.symbols,
        "result": result,
        "errors": errors,
        "boundary": "fixed universe; survivorship risk disclosed; no order",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "status": payload["status"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
