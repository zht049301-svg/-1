"""Capital/leverage sensitivity for research only."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from baq_hft.execution import AccountConstraints


@dataclass(frozen=True)
class LeverageCase:
    equity_u: float
    leverage: float
    notional_u: float
    roundtrip_cost_bps: float
    sigma_h_bps: float
    maintenance_margin_rate: float = 0.004

    def __post_init__(self) -> None:
        if (
            self.equity_u <= 0
            or self.leverage <= 0
            or self.notional_u <= 0
            or self.roundtrip_cost_bps < 0
            or self.sigma_h_bps <= 0
        ):
            raise ValueError("invalid leverage case")

    @property
    def max_notional(self) -> float:
        return self.equity_u * self.leverage

    @property
    def margin_required(self) -> float:
        return self.notional_u / self.leverage

    @property
    def roundtrip_cost_u(self) -> float:
        return self.notional_u * self.roundtrip_cost_bps / 10_000

    @property
    def cost_pct_equity(self) -> float:
        return self.roundtrip_cost_u / self.equity_u

    @property
    def sigma_move_u(self) -> float:
        return self.notional_u * self.sigma_h_bps / 10_000

    @property
    def cost_to_sigma(self) -> float:
        return self.roundtrip_cost_bps / self.sigma_h_bps

    @property
    def liquidation_buffer_pct(self) -> float:
        return max(0.0, 1 / self.leverage - self.maintenance_margin_rate)

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload.update(
            {
                "max_notional": self.max_notional,
                "margin_required": self.margin_required,
                "roundtrip_cost_u": self.roundtrip_cost_u,
                "cost_pct_equity": self.cost_pct_equity,
                "sigma_move_u": self.sigma_move_u,
                "cost_to_sigma": self.cost_to_sigma,
                "liquidation_buffer_pct": self.liquidation_buffer_pct,
            }
        )
        return payload


def default_cases(
    *,
    equity_values: tuple[float, ...] = (50.0, 100.0),
    leverage_values: tuple[float, ...] = (5.0, 10.0),
    roundtrip_cost_bps: float = 20.0194,
    sigma_h_bps: float = 2.4547,
) -> list[LeverageCase]:
    cases = []
    for equity in equity_values:
        for leverage in leverage_values:
            constraints = AccountConstraints(equity_u=equity, leverage=leverage)
            cases.append(
                LeverageCase(
                    equity_u=equity,
                    leverage=leverage,
                    notional_u=constraints.max_notional,
                    roundtrip_cost_bps=roundtrip_cost_bps,
                    sigma_h_bps=sigma_h_bps,
                )
            )
    return cases
