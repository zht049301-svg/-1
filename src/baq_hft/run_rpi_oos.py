"""Compare two independent RPI capture IC reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.rpi_oos import compare_rpi_reports


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", default="reports/rpi_compare_300s.json")
    parser.add_argument("--second", default="reports/rpi_compare_300s_b.json")
    parser.add_argument("--out", default="reports/rpi_oos_300s.json")
    args = parser.parse_args(argv)
    first = json.loads(Path(args.first).read_text(encoding="utf-8"))["predictive"]
    second = json.loads(Path(args.second).read_text(encoding="utf-8"))["predictive"]
    result = compare_rpi_reports(first, second)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "status": result["status"]}))
    return 0 if result["status"] == "CONFIRMED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
