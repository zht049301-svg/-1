"""Synchronized normal-vs-RPI book comparison."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from statistics import NormalDist, mean, median

from baq_hft.features import obi
from baq_hft.obr import OrderBook
from baq_hft.validation import spearman_ic


@dataclass(frozen=True)
class RpiComparison:
    timestamp_ms: int
    normal_mid: float
    rpi_mid: float
    mid_diff_bps: float
    normal_spread_bps: float
    rpi_spread_bps: float
    normal_depth_usd: float
    rpi_depth_usd: float
    normal_obi: float
    rpi_obi: float
    rpi_age_ms: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def compare_books(
    timestamp_ms: int,
    normal: OrderBook,
    rpi: OrderBook,
    *,
    rpi_age_ms: float | None = None,
) -> RpiComparison:
    normal_bids, normal_asks = normal.depth(5)
    rpi_bids, rpi_asks = rpi.depth(5)
    if not normal_bids or not normal_asks or not rpi_bids or not rpi_asks:
        raise ValueError("both books must have both sides")
    normal_mid = (normal_bids[0][0] + normal_asks[0][0]) / 2
    rpi_mid = (rpi_bids[0][0] + rpi_asks[0][0]) / 2
    normal_depth = sum(price * qty for price, qty in normal_bids + normal_asks)
    rpi_depth = sum(price * qty for price, qty in rpi_bids + rpi_asks)
    return RpiComparison(
        timestamp_ms=timestamp_ms,
        normal_mid=normal_mid,
        rpi_mid=rpi_mid,
        mid_diff_bps=(rpi_mid / normal_mid - 1) * 10_000,
        normal_spread_bps=(normal_asks[0][0] - normal_bids[0][0]) / normal_mid * 10_000,
        rpi_spread_bps=(rpi_asks[0][0] - rpi_bids[0][0]) / rpi_mid * 10_000,
        normal_depth_usd=normal_depth,
        rpi_depth_usd=rpi_depth,
        normal_obi=obi(
            sum(qty for _, qty in normal_bids),
            sum(qty for _, qty in normal_asks),
        ),
        rpi_obi=obi(
            sum(qty for _, qty in rpi_bids),
            sum(qty for _, qty in rpi_asks),
        ),
        rpi_age_ms=rpi_age_ms,
    )


def summarize_comparisons(items: list[RpiComparison]) -> dict:
    if not items:
        return {"samples": 0, "status": "NO_DATA"}

    def stats(values: list[float]) -> dict:
        return {
            "mean": mean(values),
            "median": median(values),
            "min": min(values),
            "max": max(values),
        }

    return {
        "samples": len(items),
        "mid_diff_bps": stats([item.mid_diff_bps for item in items]),
        "normal_spread_bps": stats([item.normal_spread_bps for item in items]),
        "rpi_spread_bps": stats([item.rpi_spread_bps for item in items]),
        "normal_depth_usd": stats([item.normal_depth_usd for item in items]),
        "rpi_depth_usd": stats([item.rpi_depth_usd for item in items]),
        "normal_obi": stats([item.normal_obi for item in items]),
        "rpi_obi": stats([item.rpi_obi for item in items]),
        "rpi_age_ms": stats(
            [item.rpi_age_ms for item in items if item.rpi_age_ms is not None]
        )
        if any(item.rpi_age_ms is not None for item in items)
        else {"count": 0},
        "status": "OBSERVATION_ONLY",
    }


def forward_mid_returns(
    items: list[RpiComparison],
    *,
    horizon_ms: int,
) -> list[float | None]:
    if horizon_ms <= 0:
        raise ValueError("horizon_ms must be positive")
    result: list[float | None] = []
    cursor = 0
    for item in items:
        target = item.timestamp_ms + horizon_ms
        if cursor < len(items) and items[cursor].timestamp_ms < item.timestamp_ms:
            cursor = 0
        while cursor < len(items) and items[cursor].timestamp_ms < target:
            cursor += 1
        if cursor >= len(items):
            result.append(None)
        else:
            result.append((items[cursor].normal_mid / item.normal_mid - 1) * 10_000)
    return result


def predictive_summary(items: list[RpiComparison]) -> dict:
    horizons = {"1s": 1_000, "5s": 5_000, "30s": 30_000}
    features = {
        "mid_diff_bps": [item.mid_diff_bps for item in items],
        "rpi_obi": [item.rpi_obi for item in items],
        "rpi_age_ms": [
            item.rpi_age_ms if item.rpi_age_ms is not None else float("nan")
            for item in items
        ],
    }
    result = {}
    for name, horizon_ms in horizons.items():
        forward = forward_mid_returns(items, horizon_ms=horizon_ms)
        valid_forward = [value for value in forward if value is not None]
        ics = {
            feature: spearman_ic(
                    [
                        value
                        for value, label in zip(values, forward)
                        if label is not None
                    ],
                    valid_forward,
                )
                for feature, values in features.items()
        }
        threshold = NormalDist().inv_cdf(1 - 0.05 / (2 * 9)) / math.sqrt(
            max(len(valid_forward), 1)
        )
        max_abs = max(abs(value) for value in ics.values())
        result[name] = {
            "samples": len(valid_forward),
            "ics": ics,
            "max_abs_ic": max_abs,
            "family_wise_threshold": threshold,
            "status": "EXPLORATORY_SIGNAL" if max_abs >= threshold else "NO_SIGNAL",
        }
    any_signal = any(
        value["status"] == "EXPLORATORY_SIGNAL" for value in result.values()
    )
    return {
        "horizons": result,
        "status": "EXPLORATORY_SIGNAL" if any_signal else "OBSERVATION_ONLY",
        "note": "future normal mid returns are labels; no fills or costs",
    }
