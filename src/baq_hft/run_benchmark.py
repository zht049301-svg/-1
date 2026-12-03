"""Run local performance benchmarks and write evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.performance import report_markdown, run_benchmark


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=int, default=5_000)
    parser.add_argument("--long-run-events", type=int, default=2_000)
    parser.add_argument("--out", default="reports/performance.json")
    parser.add_argument("--report", default="reports/performance.md")
    args = parser.parse_args(argv)
    result = run_benchmark(events=args.events, long_run_events=args.long_run_events)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path(args.report).write_text(report_markdown(result), encoding="utf-8")
    print(json.dumps({"out": str(out), "events": args.events}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
