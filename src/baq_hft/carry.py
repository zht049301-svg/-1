"""Cash-and-carry funding research model for 100U capital."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CarryAssumptions:
    capital_u: float = 100.0
    notional_u: float = 50.0
    fee_bps_per_side: float = 5.0
    days: int = 30

    def __post_init__(self) -> None:
        if self.capital_u <= 0 or self.notional_u <= 0 or self.days <= 0:
            raise ValueError("invalid carry assumptions")
        if self.notional_u > self.capital_u:
            raise ValueError("notional cannot exceed capital in this prototype")


def basis_bps(spot_close: float, perp_close: float) -> float:
    if spot_close <= 0 or perp_close <= 0:
        raise ValueError("prices must be positive")
    return (perp_close / spot_close - 1) * 10_000


def carry_result(
    *,
    funding_rates: list[tuple[int, float]],
    spot_rows: list[tuple[int, float, float, float, float, float, int]],
    perp_rows: list[tuple[int, float, float, float, float, float, int]],
    assumptions: CarryAssumptions,
) -> dict:
    if len(spot_rows) < 2 or len(perp_rows) < 2:
        raise ValueError("need at least two spot and perp rows")
    entry = spot_rows[0][0]
    exit_time = min(spot_rows[-1][0], perp_rows[-1][0])
    spot_entry = spot_rows[0][4]
    spot_exit = spot_rows[-1][4]
    perp_entry = perp_rows[0][4]
    perp_exit = perp_rows[-1][4]
    entry_basis = basis_bps(spot_entry, perp_entry)
    exit_basis = basis_bps(spot_exit, perp_exit)
    funding = sum(
        assumptions.notional_u * rate
        for timestamp, rate in funding_rates
        if entry < timestamp <= exit_time
    )
    basis_pnl = assumptions.notional_u * (entry_basis - exit_basis) / 10_000
    fees = assumptions.notional_u * assumptions.fee_bps_per_side * 4 / 10_000
    net = funding + basis_pnl - fees
    return {
        "assumptions": asdict(assumptions),
        "entry_ms": entry,
        "exit_ms": exit_time,
        "basis_entry_bps": entry_basis,
        "basis_exit_bps": exit_basis,
        "funding_pnl_u": funding,
        "basis_pnl_u": basis_pnl,
        "fees_u": fees,
        "net_pnl_u": net,
        "net_return_on_capital_bps": net / assumptions.capital_u * 10_000,
        "annualized_return_pct": net / assumptions.capital_u * 365 / assumptions.days * 100,
        "note": "delta-neutral research: long spot + short perp; 4 fee sides",
    }
