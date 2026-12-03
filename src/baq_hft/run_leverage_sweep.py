"""Run a zero-edge leverage sweep and write a risk report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.leverage_sweep import sweep


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=2000)
    parser.add_argument("--trades", type=int, default=50)
    parser.add_argument("--equity", type=float, default=50.0)
    parser.add_argument("--sigma-bps", type=float, default=8.5035)
    parser.add_argument("--cost-bps", type=float, default=20.0194)
    parser.add_argument("--json-out", default="reports/leverage_sweep_50u.json")
    parser.add_argument("--report", default="reports/leverage_sweep_50u.md")
    args = parser.parse_args(argv)
    cases = sweep(
        trials=args.trials,
        trades_per_trial=args.trades,
        initial_equity=args.equity,
        sigma_bps=args.sigma_bps,
        cost_bps=args.cost_bps,
    )
    payload = {
        "assumptions": {
            "gross_mean_bps": 0.0,
            "sigma_bps": args.sigma_bps,
            "cost_bps": args.cost_bps,
            "initial_equity": args.equity,
            "trials": args.trials,
            "trades_per_trial": args.trades,
            "model": "ZERO_EDGE_NORMAL_APPROXIMATION",
        },
        "cases": cases,
        "conclusion": (
            "With zero gross edge and positive round-trip cost, 0x is the "
            "expected-growth optimum; leverage only increases ruin risk."
        ),
    }
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Zero-Edge Leverage Sweep",
        "",
        f"- initial equity: {args.equity:.2f}U",
        f"- trades/trial: {args.trades}",
        "- gross mean: 0.0 bps (ASSUMED)",
        f"- sigma: {args.sigma_bps:.4f} bps",
        f"- round-trip cost: {args.cost_bps:.4f} bps",
        "",
        "| leverage | median terminal U | p05 U | ruin probability | median max DD |",
        "|---:|---:|---:|---:|---:|",
    ]
    for item in cases:
        lines.append(
            f"| {item['case']['leverage']:.0f}x | "
            f"{item['median_terminal_u']:.2f} | {item['p05_terminal_u']:.2f} | "
            f"{item['ruin_probability']:.1%} | {item['median_max_drawdown']:.1%} |"
        )
    lines += [
        "",
        "> Zero-edge model, not a market forecast or live trading permission.",
        "> Any positive leverage on a negative-expectancy strategy magnifies expected loss.",
        "",
    ]
    Path(args.report).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(out), "cases": len(cases)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
