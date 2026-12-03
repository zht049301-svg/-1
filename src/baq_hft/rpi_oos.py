"""Compare RPI predictive ICs from two independent capture reports."""

from __future__ import annotations


def compare_rpi_reports(first: dict, second: dict) -> dict:
    rows = []
    for horizon in sorted(set(first.get("horizons", {})) & set(second.get("horizons", {}))):
        a = first["horizons"][horizon]
        b = second["horizons"][horizon]
        for feature in sorted(set(a.get("ics", {})) & set(b.get("ics", {}))):
            value_a = a["ics"][feature]
            value_b = b["ics"][feature]
            same_sign = (value_a >= 0) == (value_b >= 0)
            strong = (
                abs(value_a) >= a.get("family_wise_threshold", 1.0)
                and abs(value_b) >= b.get("family_wise_threshold", 1.0)
            )
            rows.append(
                {
                    "horizon": horizon,
                    "feature": feature,
                    "first_ic": value_a,
                    "second_ic": value_b,
                    "same_sign": same_sign,
                    "both_above_threshold": strong,
                    "confirmed": same_sign and strong,
                }
            )
    return {
        "rows": rows,
        "confirmed": [row for row in rows if row["confirmed"]],
        "status": "CONFIRMED" if any(row["confirmed"] for row in rows) else "NOT_CONFIRMED",
        "boundary": "IC confirmation only; not a net-return or live-trading test",
    }
