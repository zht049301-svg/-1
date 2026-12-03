"""Taker-taker execution simulation with explicit costs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TakerResult:
    side: str
    entry_price: float
    exit_price: float
    gross_bps: float
    fee_bps: float
    net_bps: float


def taker_trade(
    side: str,
    *,
    entry_bid: float,
    entry_ask: float,
    exit_bid: float,
    exit_ask: float,
    fee_bps: float = 5.0,
    slippage_bps: float = 5.0,
) -> TakerResult:
    side = side.upper()
    if side not in {"LONG", "SHORT"}:
        raise ValueError("side must be LONG or SHORT")
    slip = slippage_bps / 10_000
    if side == "LONG":
        entry = entry_ask * (1 + slip)
        exit_price = exit_bid * (1 - slip)
        gross = (exit_price - entry) / entry
    else:
        entry = entry_bid * (1 - slip)
        exit_price = exit_ask * (1 + slip)
        gross = (entry - exit_price) / entry
    fees = 2 * fee_bps / 10_000
    return TakerResult(
        side=side,
        entry_price=round(entry, 8),
        exit_price=round(exit_price, 8),
        gross_bps=round(gross * 10_000, 4),
        fee_bps=round(fee_bps * 2, 4),
        net_bps=round(gross * 10_000 - fees * 10_000, 4),
    )


def stress_taker(
    side: str,
    *,
    entry_bid: float,
    entry_ask: float,
    exit_bid: float,
    exit_ask: float,
    fee_bps: float = 5.0,
    slippages: tuple[float, ...] = (0.0, 5.0, 10.0, 20.0),
) -> list[TakerResult]:
    return [
        taker_trade(
            side,
            entry_bid=entry_bid,
            entry_ask=entry_ask,
            exit_bid=exit_bid,
            exit_ask=exit_ask,
            fee_bps=fee_bps,
            slippage_bps=slippage,
        )
        for slippage in slippages
    ]
