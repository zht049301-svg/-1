"""Fixed-parameter daily time-series momentum research."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class MomentumConfig:
    lookback: int = 20
    notional_u: float = 50.0
    capital_u: float = 100.0
    fee_bps_per_side: float = 5.0

    def __post_init__(self) -> None:
        if self.lookback < 2 or self.notional_u <= 0 or self.capital_u <= 0:
            raise ValueError("invalid momentum config")


def _max_drawdown(equity: list[float]) -> float:
    peak = equity[0]
    worst = 0.0
    for value in equity:
        peak = max(peak, value)
        worst = max(worst, peak - value)
    return worst


def trade_metrics(trades: list[dict], *, capital_u: float) -> dict:
    equity = [capital_u]
    for trade in trades:
        equity.append(equity[-1] + trade["net_u"])
    wins = sum(trade["net_u"] > 0 for trade in trades)
    gross_profit = sum(max(trade["net_u"], 0) for trade in trades)
    gross_loss = -sum(min(trade["net_u"], 0) for trade in trades)
    return {
        "trade_count": len(trades),
        "final_equity_u": equity[-1],
        "net_u": equity[-1] - capital_u,
        "win_rate": wins / len(trades) if trades else 0.0,
        "profit_factor": gross_profit / gross_loss if gross_loss > 0 else None,
        "max_drawdown_u": _max_drawdown(equity),
        "avg_net_bps": sum(t["net_bps"] for t in trades) / len(trades) if trades else 0.0,
    }


def run_momentum(
    rows: list[tuple[int, float, float, float, float, float, int]],
    *,
    config: MomentumConfig = MomentumConfig(),
) -> dict:
    """Long-only 20d momentum, next-open to next-next-open, no lookahead."""
    if len(rows) <= config.lookback + 2:
        raise ValueError("not enough daily rows")
    trades = []
    for index in range(config.lookback, len(rows) - 2):
        if rows[index][4] <= rows[index - config.lookback][4]:
            continue
        entry = rows[index + 1][1]
        exit_price = rows[index + 2][1]
        gross = exit_price / entry - 1
        costs = 2 * config.fee_bps_per_side / 10_000
        net = gross - costs
        trades.append(
            {
                "signal_ms": rows[index][0],
                "entry_ms": rows[index + 1][0],
                "exit_ms": rows[index + 2][0],
                "entry": entry,
                "exit": exit_price,
                "gross_bps": gross * 10_000,
                "net_bps": net * 10_000,
                "net_u": net * config.notional_u,
            }
        )
    return {
        "config": asdict(config),
        "trades": trades,
        "metrics": trade_metrics(trades, capital_u=config.capital_u),
    }


def split_metrics(
    trades: list[dict],
    *,
    capital_u: float,
    train_end_ms: int,
    validation_end_ms: int,
) -> dict:
    return {
        "train": trade_metrics(
            [trade for trade in trades if trade["entry_ms"] < train_end_ms],
            capital_u=capital_u,
        ),
        "validation": trade_metrics(
            [
                trade
                for trade in trades
                if train_end_ms <= trade["entry_ms"] < validation_end_ms
            ],
            capital_u=capital_u,
        ),
        "holdout": trade_metrics(
            [trade for trade in trades if trade["entry_ms"] >= validation_end_ms],
            capital_u=capital_u,
        ),
    }
