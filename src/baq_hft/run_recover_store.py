"""Recover temporary Parquet partitions and rebuild a capture manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", default="data/capture_60s/events")
    parser.add_argument("--out", default="reports/event_store_recovery.json")
    args = parser.parse_args(argv)
    report = ParquetEventStore(Path(args.events)).recover()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(out),
                "promoted": len(report["promoted"]),
                "quarantined": len(report["quarantined"]),
                "invalid_final": len(report["invalid_final"]),
            }
        )
    )
    return 0 if not report["invalid_final"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
