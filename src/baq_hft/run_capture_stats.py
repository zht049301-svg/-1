"""Write observed dual-connection throughput evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.capture_stats import compute_capture_stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_60s")
    parser.add_argument("--out", default="reports/dual_connection_60s.json")
    args = parser.parse_args(argv)
    result = compute_capture_stats(args.capture)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "total_mps": result["total_messages_per_second"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
