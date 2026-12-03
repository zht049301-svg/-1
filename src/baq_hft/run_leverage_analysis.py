"""Write a 5x/10x capital sensitivity report; no live or order path."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.leverage import default_cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", default="reports/leverage_10x.json")
    parser.add_argument("--report", default="reports/leverage_10x.md")
    args = parser.parse_args(argv)
    cases = [case.to_dict() for case in default_cases()]
    payload = {
        "mode": "RESEARCH_ONLY",
        "cost_bps": 20.0194,
        "sigma_5s_bps": 2.4547,
        "cases": cases,
        "conclusion": (
            "Leverage changes margin and liquidation distance, not the required "
            "20bps gross edge. Full-notional 10x round-trip cost is 2% of equity."
        ),
    }
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 5x/10x Capital Sensitivity",
        "",
        "| equity | lev | notional | cost U | cost/equity | sigma move U | cost/sigma | liq buffer |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for case in cases:
        lines.append(
            f"| {case['equity_u']:.0f} | {case['leverage']:.0f}x | "
            f"{case['max_notional']:.0f} | {case['roundtrip_cost_u']:.4f} | "
            f"{case['cost_pct_equity']:.2%} | {case['sigma_move_u']:.4f} | "
            f"{case['cost_to_sigma']:.2f}x | {case['liquidation_buffer_pct']:.2%} |"
        )
    lines += [
        "",
        "> Research simulation only. Not live trading and not a promise of PnL.",
        "> Cost remains 20.0194bps per round trip; leverage cannot reduce it.",
        "",
    ]
    Path(args.report).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(out), "report": args.report, "cases": len(cases)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
