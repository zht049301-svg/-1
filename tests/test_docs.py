"""Documentation and traceability guards."""

from __future__ import annotations

import csv
from pathlib import Path


def test_rtm_has_all_40_unique_requirements() -> None:
    root = Path(__file__).resolve().parents[1]
    with (root / "docs" / "RTM_IMPLEMENTATION_STATUS.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))
    ids = [row["requirement_id"] for row in rows]
    assert len(ids) == 40
    assert len(set(ids)) == 40
    assert all(row["status"] for row in rows)
    assert all(row["evidence"] for row in rows)


def test_leakage_audit_has_15_rows() -> None:
    root = Path(__file__).resolve().parents[1]
    text = (root / "docs" / "RESEARCH_LEAKAGE_AUDIT_2026-12-04.md").read_text(
        encoding="utf-8"
    )
    for index in range(1, 16):
        assert f"| {index} |" in text
