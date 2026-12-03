"""Compute 5s/10s/30s/60s cost coverage from real BTCUSDT data."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from baq_hft.cost_feasibility import precheck
from baq_hft.market_rest import fetch_klines
from baq_hft.snapshot import fetch_depth_snapshot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--fee-bps", type=float, default=5.0)
    parser.add_argument("--slippage-bps", type=float, default=5.0)
    parser.add_argument(
        "--from-json",
        default=None,
        help="Use cached sigma/median/spread from an existing cost report",
    )
    parser.add_argument("--out", default="reports/cost_precheck.json")
    parser.add_argument("--report", default="reports/cost_precheck.md")
    args = parser.parse_args(argv)

    if args.from_json:
        cached = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
        sigma_1m_bps = float(cached["sigma_1m_bps"])
        median_abs_bps = float(cached["median_abs_1m_bps"])
        spread_bps = float(cached["spread_bps"])
        bars = int(cached.get("bars", 0))
    else:
        closes = fetch_klines(args.symbol, interval="1m", days=args.days)
        if len(closes) < 100:
            raise SystemExit(f"not enough klines: {len(closes)}")
        returns = [
            (closes[i] / closes[i - 1]) - 1
            for i in range(1, len(closes))
            if closes[i - 1] > 0
        ]
        sigma_1m_bps = statistics.pstdev(returns) * 10_000
        median_abs_bps = statistics.median(abs(value) for value in returns) * 10_000
        last, bids, asks = fetch_depth_snapshot(args.symbol)
        best_bid = bids[0][0]
        best_ask = asks[0][0]
        mid = (best_bid + best_ask) / 2
        spread_bps = (best_ask - best_bid) / mid * 10_000
        bars = len(closes)

    verdicts = precheck(
        sigma_1m_bps,
        spread_bps=spread_bps,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
    )
    payload = {
        "symbol": args.symbol.upper(),
        "days": args.days,
        "bars": bars,
        "sigma_1m_bps": round(sigma_1m_bps, 4),
        "median_abs_1m_bps": round(median_abs_bps, 4),
        "spread_bps": round(spread_bps, 4),
        "fee_bps": args.fee_bps,
        "slippage_bps": args.slippage_bps,
        "windows": [
            {
                "seconds": v.seconds,
                "sigma_bps": v.sigma_bps,
                "cost_bps": v.cost_bps,
                "coverage": v.coverage,
                "verdict": v.verdict,
            }
            for v in verdicts
        ],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Cost precheck",
        "",
        f"- symbol: {payload['symbol']}",
        f"- days: {payload['days']}",
        f"- bars: {payload['bars']}",
        f"- sigma 1m: {payload['sigma_1m_bps']} bps",
        f"- spread: {payload['spread_bps']} bps",
        f"- fee/slippage: {args.fee_bps}/{args.slippage_bps} bps per side",
        "",
        "| window | sigma bps | cost bps | coverage | verdict |",
        "|---:|---:|---:|---:|---|",
    ]
    for window in payload["windows"]:
        lines.append(
            f"| {window['seconds']}s | {window['sigma_bps']} | "
            f"{window['cost_bps']} | {window['coverage']} | {window['verdict']} |"
        )
    lines += ["", "Estimates use 1m sigma scaled by sqrt(t); INFERRED, not tick truth.", ""]
    Path(args.report).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
