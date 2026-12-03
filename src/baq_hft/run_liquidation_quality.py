"""Evaluate liquidation capture integrity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.liquidation_quality import evaluate_liquidation_capture


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/liquidations_300s")
    parser.add_argument("--out", default="reports/liquidation_quality.json")
    args = parser.parse_args(argv)
    result = evaluate_liquidation_capture(args.capture)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "status": result["status"]}))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
