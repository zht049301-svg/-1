"""Zero-edge leverage sweep under explicit assumptions.

This is a risk model, not a strategy backtest: gross return mean is zero,
volatility is supplied from the measured cost-precheck horizon, and every
round trip pays the measured cost.  Under a negative expected return, the
mathematically optimal exposure is zero.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass
from statistics import mean


@dataclass(frozen=True)
class SweepCase:
    leverage: float
    trials: int
    trades_per_trial: int
    initial_equity: float
    sigma_bps: float
    cost_bps: float
    seed: int = 20261204

    def run(self) -> dict:
        if (
            self.leverage < 0
            or self.trials <= 0
            or self.trades_per_trial <= 0
            or self.initial_equity <= 0
            or self.sigma_bps <= 0
            or self.cost_bps < 0
        ):
            raise ValueError("invalid sweep inputs")
        rng = random.Random(self.seed)
        terminal = []
        max_drawdowns = []
        ruined = 0
        for _ in range(self.trials):
            equity = self.initial_equity
            peak = equity
            max_drawdown = 0.0
            for _ in range(self.trades_per_trial):
                gross_bps = rng.gauss(0.0, self.sigma_bps)
                net_equity_return = self.leverage * (gross_bps - self.cost_bps) / 10_000
                equity *= max(0.0, 1.0 + net_equity_return)
                peak = max(peak, equity)
                max_drawdown = max(max_drawdown, (peak - equity) / peak if peak else 1.0)
                if equity <= self.initial_equity * 0.1:
                    ruined += 1
                    break
            terminal.append(equity)
            max_drawdowns.append(max_drawdown)
        ordered = sorted(terminal)
        return {
            "case": asdict(self),
            "median_terminal_u": ordered[len(ordered) // 2],
            "p05_terminal_u": ordered[int(0.05 * (len(ordered) - 1))],
            "p95_terminal_u": ordered[int(0.95 * (len(ordered) - 1))],
            "mean_terminal_u": mean(terminal),
            "ruin_probability": ruined / self.trials,
            "median_max_drawdown": sorted(max_drawdowns)[len(max_drawdowns) // 2],
        }


def sweep(
    *,
    leverages: tuple[float, ...] = (0.0, 1.0, 2.0, 3.0, 5.0, 10.0, 20.0),
    trials: int = 2_000,
    trades_per_trial: int = 50,
    initial_equity: float = 50.0,
    sigma_bps: float = 8.5035,
    cost_bps: float = 20.0194,
) -> list[dict]:
    return [
        SweepCase(
            leverage=leverage,
            trials=trials,
            trades_per_trial=trades_per_trial,
            initial_equity=initial_equity,
            sigma_bps=sigma_bps,
            cost_bps=cost_bps,
        ).run()
        for leverage in leverages
    ]
