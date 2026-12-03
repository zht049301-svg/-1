"""Forward and executable labels with explicit costs (no double counting)."""

from __future__ import annotations


def forward_return(mid_entry: float, mid_exit: float) -> float:
    if mid_entry <= 0:
        raise ValueError("mid_entry must be positive")
    return mid_exit / mid_entry - 1.0


def long_return(
    entry_ask: float,
    exit_bid: float,
    *,
    fee_bps: float = 5.0,
    funding_bps: float = 0.0,
    slippage_bps: float = 0.0,
) -> float:
    if entry_ask <= 0 or exit_bid <= 0:
        raise ValueError("prices must be positive")
    gross = (exit_bid - entry_ask) / entry_ask
    costs = (2 * fee_bps + funding_bps + 2 * slippage_bps) / 10_000
    return gross - costs


def short_return(
    entry_bid: float,
    exit_ask: float,
    *,
    fee_bps: float = 5.0,
    funding_bps: float = 0.0,
    slippage_bps: float = 0.0,
) -> float:
    if entry_bid <= 0 or exit_ask <= 0:
        raise ValueError("prices must be positive")
    gross = (entry_bid - exit_ask) / entry_bid
    costs = (2 * fee_bps + funding_bps + 2 * slippage_bps) / 10_000
    return gross - costs
