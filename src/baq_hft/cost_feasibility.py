"""Cost feasibility precheck for second-level windows."""

from __future__ import annotations

import math
from dataclasses import dataclass


def scale_sigma(sigma_1m_bps: float, seconds: int) -> float:
    return sigma_1m_bps * math.sqrt(seconds / 60)


def cost_coverage(edge_bps: float, cost_bps: float) -> float:
    if cost_bps <= 0:
        return float("inf")
    return edge_bps / cost_bps


@dataclass(frozen=True)
class WindowVerdict:
    seconds: int
    sigma_bps: float
    cost_bps: float
    coverage: float
    verdict: str


def precheck(
    sigma_1m_bps: float,
    *,
    spread_bps: float,
    fee_bps: float = 5.0,
    slippage_bps: float = 5.0,
    windows: tuple[int, ...] = (5, 10, 30, 60),
) -> list[WindowVerdict]:
    cost_bps = 2 * fee_bps + 2 * slippage_bps + spread_bps
    out = []
    for seconds in windows:
        sigma = scale_sigma(sigma_1m_bps, seconds)
        coverage = cost_coverage(sigma, cost_bps)
        if coverage < 1:
            verdict = "FAIL"
        elif coverage < 1.5:
            verdict = "RESEARCH_ONLY"
        else:
            verdict = "PASS"
        out.append(
            WindowVerdict(
                seconds=seconds,
                sigma_bps=round(sigma, 4),
                cost_bps=round(cost_bps, 4),
                coverage=round(coverage, 4),
                verdict=verdict,
            )
        )
    return out
