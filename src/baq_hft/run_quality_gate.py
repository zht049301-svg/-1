"""Evaluate a capture against G0-A..F and write JSON/Markdown evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.quality import evaluate_capture, report_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_5s_b")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--raw")
    parser.add_argument("--out", default="reports/g0_quality.json")
    parser.add_argument("--report", default="reports/g0_quality.md")
    args = parser.parse_args(argv)
    result = evaluate_capture(
        args.capture,
        symbol=args.symbol,
        raw_path=args.raw,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(report_markdown(result), encoding="utf-8")
    print(json.dumps({"overall": result["overall"], "out": str(out)}, ensure_ascii=False))
    return 0 if result["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
