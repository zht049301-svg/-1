"""Cash-and-carry arithmetic tests."""

from __future__ import annotations

from baq_hft.carry import CarryAssumptions, basis_bps, carry_result


def test_basis_and_carry() -> None:
    assert abs(basis_bps(100, 101) - 100) < 1e-9
    spot = [
        (0, 100, 100, 100, 100, 1, 1),
        (8 * 3_600_000, 100, 100, 100, 100, 1, 8 * 3_600_000),
    ]
    perp = [
        (0, 101, 101, 101, 101, 1, 1),
        (8 * 3_600_000, 100, 100, 100, 100, 1, 8 * 3_600_000),
    ]
    result = carry_result(
        funding_rates=[(8 * 3_600_000, 0.0001)],
        spot_rows=spot,
        perp_rows=perp,
        assumptions=CarryAssumptions(days=1, notional_u=50),
    )
    assert abs(result["basis_entry_bps"] - 100) < 1e-9
    assert abs(result["basis_exit_bps"]) < 1e-9
    assert result["net_pnl_u"] > 0
