"""Funding-settlement cost helpers for research labels and simulation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FundingEvent:
    timestamp_ms: int
    rate: float


def funding_pnl_quote(
    side: str,
    *,
    notional: float,
    entry_ms: int,
    exit_ms: int,
    events: list[FundingEvent],
) -> float:
    """Signed funding PnL in quote currency.

    Positive funding rates are paid by longs and received by shorts.  A
    settlement is charged when ``entry_ms < timestamp <= exit_ms``.  The
    function does not infer a rate or a settlement time; callers must supply
    the official events.
    """
    side = side.upper()
    if side not in {"LONG", "SHORT"}:
        raise ValueError("side must be LONG or SHORT")
    if notional < 0 or exit_ms < entry_ms:
        raise ValueError("invalid funding window")
    total = 0.0
    for event in events:
        if entry_ms < event.timestamp_ms <= exit_ms:
            payment = notional * event.rate
            total += payment if side == "SHORT" else -payment
    return total


def funding_cost_bps(
    side: str,
    *,
    notional: float,
    entry_ms: int,
    exit_ms: int,
    events: list[FundingEvent],
) -> float:
    if notional <= 0:
        raise ValueError("notional must be positive")
    return -funding_pnl_quote(
        side,
        notional=notional,
        entry_ms=entry_ms,
        exit_ms=exit_ms,
        events=events,
    ) / notional * 10_000
