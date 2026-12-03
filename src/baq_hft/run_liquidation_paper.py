"""Observe liquidation windows without placing orders."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore, liquidation_events_dir
from baq_hft.liquidation import summarize_liquidations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/liquidations")
    parser.add_argument("--out", default="reports/liquidation_paper.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    orders = ParquetEventStore(liquidation_events_dir(capture)).read_liquidations(um_only=True)
    summary = summarize_liquidations(orders)
    summary.update(
        {
            "capture": str(capture),
            "trades": 0,
            "net_u": 0.0,
            "mode": "OBSERVATION_ONLY",
            "boundary": "public liquidation data only; no account, no key, no order",
        }
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "events": summary["events"], "trades": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
